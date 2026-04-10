from __future__ import annotations

from typing import Dict

import requests


def fetch_current_weather(latitude: float = 12.9716, longitude: float = 77.5946, timeout_sec: int = 4) -> Dict:
    """
    Fetch current weather from Open-Meteo (free, no API key).
    Default location targets Bengaluru city center.
    """
    url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={latitude}&longitude={longitude}"
        "&current=temperature_2m,precipitation,rain,wind_speed_10m,weather_code"
    )
    try:
        response = requests.get(url, timeout=timeout_sec)
        response.raise_for_status()
        current = response.json().get("current", {})
        return {
            "enabled": True,
            "provider": "open-meteo",
            "temperature_c": current.get("temperature_2m"),
            "precipitation_mm": current.get("precipitation"),
            "rain_mm": current.get("rain"),
            "wind_speed_kmh": current.get("wind_speed_10m"),
            "weather_code": current.get("weather_code"),
        }
    except Exception as exc:  # noqa: BLE001
        return {"enabled": False, "provider": "open-meteo", "error": str(exc)}
