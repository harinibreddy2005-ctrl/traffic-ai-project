# AI-Based Traffic Management System with Behavior Prediction

Working prototype that simulates congestion, predicts behavior-driven rerouting, and recommends stable routes.

## Project Structure

```text
traffic-ai-project/
├── backend/
│   ├── app.py
│   ├── simulation.py
│   ├── ai_model.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   └── package.json
└── README.md
```

## Features Implemented

- Real-time congestion simulation from historical baseline + live-like demand factors.
- Driver behavior prediction with chain reaction:
  - If Road A is congested, 60% overflow reroutes to Road B.
  - Secondary congestion risk is calculated and returned.
- Intent-based reason generation:
  - Office rush
  - Event spike
  - Evening mobility patterns
- Route recommendations:
  - Risky vs stable routes
  - Warnings like "This route may become congested"
- Pedestrian-aware smart control simulation concept:
  - Timeline output can be used to adapt signal timing under surge scenarios.
- Frontend with:
  - Login page (simple, no auth)
  - Dashboard
  - Route planner
  - Color-coded status cards and congestion trend chart

## Tech Stack

### Frontend
- React
- Vite
- JavaScript
- CSS

### Backend
- Flask
- Python

### APIs
- Open-Meteo API
- TomTom Traffic Flow API (optional)

### AI & Simulation
- Traffic Simulation
- Driver Behavior Prediction
- Route Recommendation System

## Backend APIs (Flask)

Base URL: `http://localhost:5000`

### `POST /simulate`
Runs traffic simulation and returns:
- Road states (`green`, `yellow`, `red`)
- Vehicle counts/capacities
- Behavior chain reaction
- Congestion timeline

Example request body:

```json
{
  "source": "North Hub",
  "destination": "Tech Park",
  "scenario": "office_rush",
  "time": "17:30"
}
```

### `POST /predict`
Returns AI-style prediction output, e.g.:

```json
{
  "routeA": "20 min (may become 35 min)",
  "routeB": "25 min (stable, may become 31 min)",
  "reason": "office rush + rerouting behavior"
}
```

### `POST /routes`
Returns recommended route cards for planner UI:
- Route A (risky)
- Route B (stable)
- Route C (alternate)

## Local Setup

## 1) Backend

```bash
cd backend
python -m pip install -r requirements.txt
python app.py
```

Backend runs at `http://localhost:5000`.

## 2) Frontend

In a new terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at `http://localhost:5173` (default Vite port).

## Demo Flow

1. Open frontend and login with any name.
2. Choose scenario (`Office Rush`, `Sudden Congestion`, `Event Spike`) and time (`17:30` recommended).
3. Click **Run AI Simulation**.
4. Dashboard shows:
   - Road color changes (green/yellow/red)
   - Congestion reason
   - Chain reaction due to rerouting
5. Route Planner shows:
   - Route A risky warning
   - Route B stable suggestion
   - JSON-style prediction summary

## Notes

- Prototype prioritizes clear behavior prediction and demo visualization over high-fidelity traffic physics.
- You can tune thresholds and reroute percentages in `backend/simulation.py`.

## Live data sources

- **Weather** — Every `/simulate` (and related) call fetches **current weather from [Open-Meteo](https://open-meteo.com/)** (no API key). The dashboard shows this under “Current weather (Open-Meteo)”.
- **Traffic** — By default, road congestion is **simulated**. For **TomTom** live flow on the demo roads, use a free developer key and the UI checkbox below.

### TomTom live traffic (optional)

1. Create a TomTom developer account and API key.
2. Before starting the backend, set the environment variable, for example in PowerShell:  
   `$env:TOMTOM_API_KEY="your_key"`
3. In the UI, check **Use TomTom live traffic (TOMTOM_API_KEY)**.

The API used is TomTom **Traffic Flow — Flow segment data** (`flowSegmentData`). If the key is missing or the request fails, the backend keeps **simulation** traffic and puts the reason in `meta.traffic_note` (also shown in the dashboard source strip).
## Future Enhancements

- Integration with real-time CCTV feeds
- Machine learning models trained on real traffic datasets
- Adaptive traffic signal optimization
- Historical traffic analytics dashboard
- Emergency vehicle priority routing
- Multi-city traffic network support