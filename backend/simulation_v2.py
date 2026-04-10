from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import random
from typing import Dict, List


@dataclass
class RoadState:
    name: str
    capacity: int
    base_count: int
    travel_time: int
    vehicle_count: int = 0
    congestion_index: float = 0.0
    status: str = "green"


def get_peak_factor(hour: int, minute: int) -> float:
    total_minutes = (hour * 60) + minute
    evening_peak = 17 * 60 + 30
    morning_peak = 9 * 60
    if abs(total_minutes - evening_peak) <= 45:
        return 1.55
    if abs(total_minutes - morning_peak) <= 40:
        return 1.35
    return 1.0


def infer_event_reason(scenario: str, hour: int) -> str:
    if scenario == "office_rush":
        return "office rush"
    if scenario == "event_spike":
        return "city event near destination"
    if hour >= 17:
        return "evening mobility pattern"
    return "normal urban demand"


def _status_by_density(density: float) -> str:
    if density >= 1.0:
        return "red"
    if density >= 0.75:
        return "yellow"
    return "green"


def run_simulation(
    scenario: str = "office_rush",
    source: str = "North Hub",
    destination: str = "Tech Park",
    current_time: str | None = None,
    reroute_rate: float = 0.60,
    live_overrides: Dict | None = None,
    data_source: str = "simulation",
) -> Dict:
    now = datetime.now()
    if current_time:
        hour, minute = [int(part) for part in current_time.split(":")]
    else:
        hour = now.hour
        minute = now.minute

    peak_factor = get_peak_factor(hour, minute)
    random_noise = random.uniform(0.93, 1.1)

    roads: Dict[str, RoadState] = {
        "A": RoadState("Road A", capacity=120, base_count=90, travel_time=20),
        "B": RoadState("Road B", capacity=130, base_count=75, travel_time=25),
        "C": RoadState("Road C", capacity=100, base_count=70, travel_time=28),
    }

    scenario_boost = {"office_rush": 1.3, "sudden_congestion": 1.25, "event_spike": 1.4}.get(scenario, 1.0)

    for road in roads.values():
        road.vehicle_count = int(road.base_count * peak_factor * random_noise * scenario_boost)
        if scenario == "sudden_congestion" and road.name == "Road A":
            road.vehicle_count += 35
        if scenario == "event_spike" and road.name in ("Road A", "Road C"):
            road.vehicle_count += 25
        road.congestion_index = road.vehicle_count / road.capacity
        road.status = _status_by_density(road.congestion_index)

    if live_overrides:
        for key, override in live_overrides.items():
            road = roads.get(key)
            if not road:
                continue
            congestion_index = float(override.get("congestion_index", road.congestion_index))
            road.congestion_index = max(0.2, min(2.0, congestion_index))
            road.vehicle_count = int(road.capacity * road.congestion_index)
            road.status = _status_by_density(road.congestion_index)
            if override.get("base_travel_time_min"):
                road.travel_time = int(override["base_travel_time_min"])

    chain_reaction: List[str] = []
    rerouted = 0
    safe_reroute_rate = max(0.0, min(1.0, reroute_rate))
    if roads["A"].status == "red":
        excess = max(roads["A"].vehicle_count - roads["A"].capacity, 0)
        rerouted = int(excess * safe_reroute_rate)
        roads["A"].vehicle_count -= rerouted
        roads["B"].vehicle_count += rerouted
        chain_reaction.append(
            f"Road A congestion triggers reroute of ~{rerouted} vehicles to Road B ({int(safe_reroute_rate * 100)}% spillover)."
        )
        roads["A"].congestion_index = roads["A"].vehicle_count / roads["A"].capacity
        roads["A"].status = _status_by_density(roads["A"].congestion_index)
        roads["B"].congestion_index = roads["B"].vehicle_count / roads["B"].capacity
        roads["B"].status = _status_by_density(roads["B"].congestion_index)
        if roads["B"].status == "red":
            chain_reaction.append("Secondary congestion detected: Road B turns red after reroute inflow.")
        elif roads["B"].status == "yellow":
            chain_reaction.append("Road B degrades to yellow, risk of secondary congestion is high.")
    else:
        chain_reaction.append("No major rerouting chain reaction: Road A is not fully congested.")

    reason = infer_event_reason(scenario, hour)
    if rerouted:
        reason = f"{reason} + rerouting behavior"
    if data_source != "simulation":
        reason = f"{reason} + live traffic feed"

    timeline = []
    for minute_mark in range(0, 25, 5):
        factor = 1 + (minute_mark / 100)
        timeline.append(
            {
                "minute": minute_mark,
                "roadA": min(2.0, roads["A"].congestion_index * factor),
                "roadB": min(2.0, roads["B"].congestion_index * factor),
                "roadC": min(2.0, roads["C"].congestion_index * factor),
            }
        )

    return {
        "meta": {
            "time": f"{hour:02d}:{minute:02d}",
            "source": source,
            "destination": destination,
            "scenario": scenario,
            "reason": reason,
            "data_source": data_source,
        },
        "roads": {
            key: {
                "name": value.name,
                "vehicle_count": value.vehicle_count,
                "capacity": value.capacity,
                "congestion_index": round(value.congestion_index, 2),
                "status": value.status,
                "base_travel_time_min": value.travel_time,
            }
            for key, value in roads.items()
        },
        "behavior_prediction": {
            "reroute_rate_if_congested": round(safe_reroute_rate, 2),
            "rerouted_vehicles": rerouted,
            "chain_reaction": chain_reaction,
        },
        "timeline": timeline,
    }
