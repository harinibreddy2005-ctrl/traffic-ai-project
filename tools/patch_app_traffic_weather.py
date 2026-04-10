from pathlib import Path

p = Path(__file__).resolve().parents[1] / "frontend" / "src" / "App.jsx"
t = p.read_text(encoding="utf-8").replace("\r\n", "\n")

t = t.replace(
    "  const [autoRefresh, setAutoRefresh] = useState(true)\n  const [history, setHistory] = useState([])",
    "  const [autoRefresh, setAutoRefresh] = useState(true)\n  const [useRealtime, setUseRealtime] = useState(false)\n  const [history, setHistory] = useState([])",
)
t = t.replace(
    "const payload = { source, destination, scenario, time, reroute_percent: reroutePercent }",
    "const payload = { source, destination, scenario, time, reroute_percent: reroutePercent, use_realtime: useRealtime }",
)
t = t.replace(
    "[page, autoRefresh, source, destination, scenario, time, reroutePercent])",
    "[page, autoRefresh, source, destination, scenario, time, reroutePercent, useRealtime])",
)

old = """        <div className="controls-row">
          <label className="toggle">
            <input
              type="checkbox"
              checked={autoRefresh}
              onChange={(event) => setAutoRefresh(event.target.checked)}
            />
            Auto-refresh every 5s
          </label>
        </div>
        <button onClick={runAnalysis} disabled={loading}>
          {loading ? 'Running simulation...' : 'Run AI Simulation'}
        </button>
      </section>

      {page === 'dashboard' && (
        <section className="dashboard-grid">
          <div className="panel">
            <h3>Traffic KPI Snapshot</h3>
"""

new = """        <div className="controls-row">
          <label className="toggle">
            <input
              type="checkbox"
              checked={autoRefresh}
              onChange={(event) => setAutoRefresh(event.target.checked)}
            />
            Auto-refresh every 5s
          </label>
          <label className="toggle">
            <input
              type="checkbox"
              checked={useRealtime}
              onChange={(event) => setUseRealtime(event.target.checked)}
            />
            Use TomTom live traffic (set TOMTOM_API_KEY in backend terminal)
          </label>
        </div>
        <button onClick={runAnalysis} disabled={loading}>
          {loading ? 'Running simulation...' : 'Run AI Simulation'}
        </button>
        {simData?.meta && (
          <div className="source-strip">
            <p>
              <strong>Traffic data:</strong> {simData.meta.traffic_source || 'simulation'}
              {simData.meta.traffic_note ? ` — ${simData.meta.traffic_note}` : ''}
            </p>
            <p className="muted">
              Weather always uses Open-Meteo (free, no key). TomTom is only for road speeds when enabled above.
            </p>
          </div>
        )}
      </section>

      {page === 'dashboard' && (
        <section className="dashboard-grid">
          <div className="panel">
            <h3>Current weather (Open-Meteo)</h3>
            {!simData?.weather && <p>Run simulation to load weather.</p>}
            {simData?.weather && (
              <div className="weather-grid">
                <div className="kpi-card">
                  <p>Temp</p>
                  <h4>{simData.weather.temperature_c ?? '--'}°C</h4>
                </div>
                <div className="kpi-card">
                  <p>Rain</p>
                  <h4>{simData.weather.rain_mm ?? 0} mm</h4>
                </div>
                <div className="kpi-card">
                  <p>Wind</p>
                  <h4>{simData.weather.wind_speed_kmh ?? '--'} km/h</h4>
                </div>
                <div className="kpi-card">
                  <p>Weather source</p>
                  <h4>{simData.meta?.weather_source || 'none'}</h4>
                </div>
              </div>
            )}
          </div>

          <div className="panel">
            <h3>Traffic KPI Snapshot</h3>
"""

if old not in t:
    raise SystemExit("block not found")
t = t.replace(old, new)

t = t.replace(
    "              <p>Intent reason: {routes.reason}</p>",
    "              <p>Intent reason: {routes.reason}</p>\n              <p>Traffic: {predictions?.traffic_source} {predictions?.traffic_note ? `(${predictions.traffic_note})` : ''}</p>\n              <p>Weather impact: {predictions?.weather_impact || 'n/a'}</p>",
)

p.write_text(t, encoding="utf-8")
print("patched")
