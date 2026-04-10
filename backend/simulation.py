from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import random
from typing import Any, Dict, List, Optional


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
    """Return demand factor by time-of-day."""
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


def _apply_live_to_roads(roads: Dict[str, RoadState], live_roads: Dict[str, Dict[str, Any]]) -> None:
    for key, ov in live_roads.items():
        if key not in roads:
            continue
        road = roads[key]
        density = float(ov.get("congestion_index", road.congestion_index))
        road.congestion_index = round(max(0.2, min(2.0, density)), 2)
        road.vehicle_count = max(0, int(round(road.congestion_index * road.capacity)))
        bt = ov.get("base_travel_time_min")
        if bt is not None:
            road.travel_time = max(5, int(bt))
        road.status = _status_by_density(road.congestion_index)


def run_simulation(
    scenario: str = "office_rush",
    source: str = "North Hub",
    destination: str = "Tech Park",
    current_time: str | None = None,
    reroute_rate: float = 0.60,
    weather: Optional[Dict[str, Any]] = None,
    live_overrides: Optional[Dict[str, Any]] = None,
) -> Dict:
    """Simulate traffic and rerouting chain reaction."""
    now = datetime.now()
    if current_time:
        hour, minute = [int(part) for part in current_time.split(":")]
    else:
        hour = now.hour
        minute = now.minute

    peak_factor = get_peak_factor(hour, minute)
    random_noise = random.uniform(0.93, 1.1)

    weather_boost = 1.0
    weather_note = "normal conditions"
    if weather and weather.get("enabled"):
        rain = float(weather.get("rain_mm") or 0)
        if rain >= 1.0:
            weather_boost += min(0.22, 0.06 * rain)
            weather_note = f"rain ({rain:.1f} mm) lifts cautious-driving demand"
        elif rain > 0.1:
            weather_boost += 0.05
            weather_note = "light rain slightly increases demand"
        temp = weather.get("temperature_c")
        if temp is not None and float(temp) >= 33:
            weather_boost += 0.05
            weather_note = (
                f"{weather_note}; heat may add short trips"
                if weather_note != "normal conditions"
                else "heat may add short trips"
            )

    if live_overrides is None:
        traffic_source = "simulation"
        traffic_note: str | None = None
    elif live_overrides.get("enabled"):
        traffic_source = "tomtom_live"
        traffic_note = None
    else:
        traffic_source = "simulation"
        traffic_note = live_overrides.get("error") or "Live traffic unavailable"

    roads: Dict[str, RoadState] = {
        "A": RoadState("Road A", capacity=120, base_count=90, travel_time=20),
        "B": RoadState("Road B", capacity=130, base_count=75, travel_time=25),
        "C": RoadState("Road C", capacity=100, base_count=70, travel_time=28),
    }

    scenario_boost = {"office_rush": 1.3, "sudden_congestion": 1.25, "event_spike": 1.4}.get(
        scenario, 1.0
    )

    # Initial load
    for road in roads.values():
        road.vehicle_count = int(
            road.base_count * peak_factor * random_noise * scenario_boost * weather_boost
        )
        if scenario == "sudden_congestion" and road.name == "Road A":
            road.vehicle_count += 35
        if scenario == "event_spike" and road.name in ("Road A", "Road C"):
            road.vehicle_count += 25

        road.congestion_index = road.vehicle_count / road.capacity
        road.status = _status_by_density(road.congestion_index)

    if live_overrides and live_overrides.get("enabled") and live_overrides.get("roads"):
        _apply_live_to_roads(roads, live_overrides["roads"])

    # Behavior prediction: if A congested, configured share of excess demand shifts to B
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

    weather_out = dict(weather) if weather else {"enabled": False}

    return {
        "meta": {
            "time": f"{hour:02d}:{minute:02d}",
            "source": source,
            "destination": destination,
            "scenario": scenario,
            "reason": reason,
            "weather_source": (weather or {}).get("provider") if weather and weather.get("enabled") else None,
            "weather_note": weather_note,
            "traffic_source": traffic_source,
            "traffic_note": traffic_note,
        },
        "weather": weather_out,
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
