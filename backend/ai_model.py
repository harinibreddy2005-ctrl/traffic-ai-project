from __future__ import annotations

from typing import Dict


def _future_time(current: int, density: float, role: str) -> int:
    if role == "risky":
        multiplier = 1 + (0.75 * max(density, 0.7))
    elif role == "stable":
        multiplier = 1 + (0.35 * max(min(density, 1.0), 0.45))
    else:
        multiplier = 1 + (0.55 * max(min(density, 1.2), 0.6))
    return int(current * multiplier)


def _weather_impact(weather: Dict | None) -> str:
    if not weather or not weather.get("enabled"):
        return "weather unavailable"
    rain = float(weather.get("rain_mm") or 0)
    wind = float(weather.get("wind_speed_kmh") or 0)
    if rain >= 1.0 or wind >= 25:
        return "high weather impact"
    if rain > 0 or wind >= 18:
        return "moderate weather impact"
    return "low weather impact"


def build_predictions(sim_data: Dict) -> Dict:
    roads = sim_data["roads"]
    meta = sim_data["meta"]
    reason = meta["reason"]
    road_a = roads["A"]
    road_b = roads["B"]
    road_c = roads["C"]

    future_a = _future_time(road_a["base_travel_time_min"], road_a["congestion_index"], "risky")
    future_b = _future_time(road_b["base_travel_time_min"], road_b["congestion_index"], "stable")
    future_c = _future_time(road_c["base_travel_time_min"], road_c["congestion_index"], "normal")

    risky_tag = "high risk" if road_a["status"] == "red" else "watch closely"
    stable_tag = "stable" if road_b["status"] != "red" else "degrading"

    return {
        "routeA": f'{road_a["base_travel_time_min"]} min (may become {future_a} min)',
        "routeB": f'{road_b["base_travel_time_min"]} min (stable, may become {future_b} min)',
        "routeC": f'{road_c["base_travel_time_min"]} min (alternate, may become {future_c} min)',
        "risk": {"routeA": risky_tag, "routeB": stable_tag},
        "reason": reason,
        "traffic_source": meta.get("traffic_source", "simulation"),
        "traffic_note": meta.get("traffic_note"),
        "weather_impact": _weather_impact(sim_data.get("weather")),
        "chain_reaction": sim_data["behavior_prediction"]["chain_reaction"],
    }


def suggest_routes(sim_data: Dict, source: str, destination: str) -> Dict:
    roads = sim_data["roads"]

    route_a_risk = "This route may become congested" if roads["A"]["status"] != "green" else "Low risk"
    route_b_risk = (
        "Stable under current behavior model" if roads["B"]["status"] != "red" else "May degrade due to rerouting"
    )

    return {
        "source": source,
        "destination": destination,
        "recommended_routes": [
            {
                "name": "Route A",
                "via": "Road A",
                "current_eta_min": roads["A"]["base_travel_time_min"],
                "status": roads["A"]["status"],
                "warning": route_a_risk,
            },
            {
                "name": "Route B",
                "via": "Road B",
                "current_eta_min": roads["B"]["base_travel_time_min"],
                "status": roads["B"]["status"],
                "warning": route_b_risk,
            },
            {
                "name": "Route C",
                "via": "Road C",
                "current_eta_min": roads["C"]["base_travel_time_min"],
                "status": roads["C"]["status"],
                "warning": "Fallback route with moderate stability",
            },
        ],
        "best_option": "Route B" if roads["B"]["status"] != "red" else "Route C",
        "reason": sim_data["meta"]["reason"],
    }
