from __future__ import annotations

import os
from typing import Dict

import requests

TOMTOM_POINTS = {
    "A": "12.9732,77.5975",
    "B": "12.9721,77.5960",
    "C": "12.9715,77.5994",
}


def _density_from_speed(current_speed: float, free_speed: float) -> float:
    if current_speed <= 0 or free_speed <= 0:
        return 1.2
    ratio = current_speed / free_speed
    jam_factor = max(0.0, min(1.0, 1 - ratio))
    return round(max(0.45, min(1.7, 0.55 + (jam_factor * 1.1))), 2)


def fetch_live_road_overrides(timeout_sec: int = 4) -> Dict:
    """TomTom Traffic Flow — needs TOMTOM_API_KEY env var."""
    api_key = (os.getenv("TOMTOM_API_KEY") or "").strip()
    if not api_key:
        return {"enabled": False, "error": "TOMTOM_API_KEY missing (set env var before python app.py)"}

    overrides: Dict[str, Dict] = {}
    for road_key, point in TOMTOM_POINTS.items():
        url = (
            "https://api.tomtom.com/traffic/services/4/flowSegmentData/absolute/10/json"
            f"?key={api_key}&point={point}"
        )
        response = requests.get(url, timeout=timeout_sec)
        if response.status_code != 200:
            snippet = (response.text or "")[:200].replace("\n", " ")
            return {
                "enabled": False,
                "error": f"TomTom HTTP {response.status_code} (road {road_key}): {snippet}",
            }
        try:
            data = response.json()
        except ValueError:
            return {"enabled": False, "error": f"TomTom invalid JSON for road {road_key}"}

        flow = data.get("flowSegmentData") or {}
        current_speed = float(flow.get("currentSpeed", 0))
        free_speed = float(flow.get("freeFlowSpeed", 0))
        current_travel_sec = float(flow.get("currentTravelTime", 0))

        overrides[road_key] = {
            "congestion_index": _density_from_speed(current_speed, free_speed),
            "base_travel_time_min": max(8, int(round(current_travel_sec / 60))) if current_travel_sec else None,
            "current_speed_kmph": current_speed,
            "free_flow_speed_kmph": free_speed,
        }

    return {"enabled": True, "provider": "tomtom", "roads": overrides}
