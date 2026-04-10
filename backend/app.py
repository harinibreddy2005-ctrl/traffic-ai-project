from __future__ import annotations

from flask import Flask, jsonify, request
from flask_cors import CORS

from ai_model import build_predictions, suggest_routes
from realtime_traffic import fetch_live_road_overrides
from simulation import run_simulation
from weather_service import fetch_current_weather

app = Flask(__name__)
CORS(app)


def _payload_with_defaults(payload):
    source = payload.get("source", "North Hub")
    destination = payload.get("destination", "Tech Park")
    scenario = payload.get("scenario", "office_rush")
    current_time = payload.get("time")
    reroute_percent = payload.get("reroute_percent", 60)
    latitude = payload.get("latitude", 12.9716)
    longitude = payload.get("longitude", 77.5946)
    use_realtime = bool(payload.get("use_realtime"))
    try:
        reroute_rate = float(reroute_percent) / 100.0
    except (TypeError, ValueError):
        reroute_rate = 0.60
    reroute_rate = max(0.0, min(1.0, reroute_rate))
    try:
        lat = float(latitude)
        lon = float(longitude)
    except (TypeError, ValueError):
        lat, lon = 12.9716, 77.5946
    return source, destination, scenario, current_time, reroute_rate, lat, lon, use_realtime


def _run(payload):
    source, destination, scenario, current_time, reroute_rate, lat, lon, use_realtime = _payload_with_defaults(
        payload
    )
    weather = fetch_current_weather(latitude=lat, longitude=lon)
    live_overrides = fetch_live_road_overrides() if use_realtime else None
    return run_simulation(
        scenario=scenario,
        source=source,
        destination=destination,
        current_time=current_time,
        reroute_rate=reroute_rate,
        weather=weather,
        live_overrides=live_overrides,
    )


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.post("/simulate")
def simulate():
    return jsonify(_run(request.get_json(silent=True) or {}))


@app.post("/predict")
def predict():
    sim_data = _run(request.get_json(silent=True) or {})
    return jsonify(build_predictions(sim_data))


@app.post("/routes")
def routes():
    sim_data = _run(request.get_json(silent=True) or {})
    return jsonify(suggest_routes(sim_data, sim_data["meta"]["source"], sim_data["meta"]["destination"]))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
