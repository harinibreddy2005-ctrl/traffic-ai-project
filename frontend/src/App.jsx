import { useEffect, useMemo, useState } from 'react'
import './App.css'

const API_BASE = 'http://localhost:5000'

const statusColor = { green: 'green', yellow: 'yellow', red: 'red' }

function RouteCard({ route }) {
  return (
    <div className={`route-card ${statusColor[route.status] || 'yellow'}`}>
      <div className="route-top">
        <h3>{route.name}</h3>
        <span className={`pill ${statusColor[route.status] || 'yellow'}`}>{route.status.toUpperCase()}</span>
      </div>
      <p>Via: {route.via}</p>
      <p>ETA: {route.current_eta_min} min</p>
      <p className="warning">{route.warning}</p>
    </div>
  )
}

function App() {
  const [page, setPage] = useState('login')
  const [name, setName] = useState('')
  const [source, setSource] = useState('North Hub')
  const [destination, setDestination] = useState('Tech Park')
  const [scenario, setScenario] = useState('office_rush')
  const [time, setTime] = useState('17:30')
  const [simData, setSimData] = useState(null)
  const [predictions, setPredictions] = useState(null)
  const [routes, setRoutes] = useState(null)
  const [reroutePercent, setReroutePercent] = useState(60)
  const [autoRefresh, setAutoRefresh] = useState(true)
  const [useRealtime, setUseRealtime] = useState(false)
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(false)

  const roadEntries = useMemo(() => (simData?.roads ? Object.values(simData.roads) : []), [simData])

  const runAnalysis = async () => {
    setLoading(true)
    try {
      const payload = { source, destination, scenario, time, reroute_percent: reroutePercent, use_realtime: useRealtime }
      const [simRes, predRes, routeRes] = await Promise.all([
        fetch(`${API_BASE}/simulate`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) }),
        fetch(`${API_BASE}/predict`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) }),
        fetch(`${API_BASE}/routes`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) }),
      ])
      const simJson = await simRes.json()
      const predJson = await predRes.json()
      const routeJson = await routeRes.json()
      setSimData(simJson)
      setPredictions(predJson)
      setRoutes(routeJson)
      setHistory((prev) => {
        const averageDensity = (simJson.roads.A.congestion_index + simJson.roads.B.congestion_index + simJson.roads.C.congestion_index) / 3
        return [...prev.slice(-11), { at: new Date().toLocaleTimeString(), avg: Number(averageDensity.toFixed(2)), rerouted: simJson.behavior_prediction?.rerouted_vehicles || 0 }]
      })
    } catch (e) {
      alert('Could not reach backend. Start Flask server on port 5000.')
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (page !== 'dashboard' || !autoRefresh) return
    const t = window.setInterval(runAnalysis, 5000)
    return () => window.clearInterval(t)
  }, [page, autoRefresh, source, destination, scenario, time, reroutePercent, useRealtime])

  const kpis = useMemo(() => {
    if (!simData?.roads) return null
    const roadValues = Object.values(simData.roads)
    const avgDensity = roadValues.reduce((s, r) => s + r.congestion_index, 0) / roadValues.length
    return {
      avgDensity: avgDensity.toFixed(2),
      congestedCount: roadValues.filter((r) => r.status === 'red').length,
      watchCount: roadValues.filter((r) => r.status === 'yellow').length,
      rerouted: simData.behavior_prediction?.rerouted_vehicles || 0,
    }
  }, [simData])

  if (page === 'login') {
    return (
      <div className="app-shell center">
        <div className="panel login-card">
          <h1>AI Traffic Management</h1>
          <p>Behavior-aware traffic intelligence and route stability assistant.</p>
          <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Enter your name" />
          <button onClick={() => setPage('dashboard')}>Enter Dashboard</button>
        </div>
      </div>
    )
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div>
          <h2>Traffic AI Control Center</h2>
          <p>{name ? `Operator: ${name}` : 'Demo mode'}</p>
        </div>
        <nav>
          <button className={page === 'dashboard' ? 'active' : ''} onClick={() => setPage('dashboard')}>Dashboard</button>
          <button className={page === 'planner' ? 'active' : ''} onClick={() => setPage('planner')}>Route Planner</button>
          <button className="ghost" onClick={() => setPage('login')}>Logout</button>
        </nav>
      </header>

      <section className="panel filters">
        <h3>Simulation Controls</h3>
        <div className="grid">
          <label>Source<input value={source} onChange={(e) => setSource(e.target.value)} /></label>
          <label>Destination<input value={destination} onChange={(e) => setDestination(e.target.value)} /></label>
          <label>Scenario<select value={scenario} onChange={(e) => setScenario(e.target.value)}>
            <option value="office_rush">Office Rush</option>
            <option value="sudden_congestion">Sudden Congestion</option>
            <option value="event_spike">Event Spike</option>
          </select></label>
          <label>Time<input type="time" value={time} onChange={(e) => setTime(e.target.value)} /></label>
          <label>Reroute if congested: {reroutePercent}%<input type="range" min="0" max="100" value={reroutePercent} onChange={(e) => setReroutePercent(Number(e.target.value))} /></label>
        </div>
        <div className="controls-row">
          <label className="toggle"><input type="checkbox" checked={autoRefresh} onChange={(e) => setAutoRefresh(e.target.checked)} />Auto-refresh every 5s</label>
          <label className="toggle"><input type="checkbox" checked={useRealtime} onChange={(e) => setUseRealtime(e.target.checked)} />Use TomTom live traffic (TOMTOM_API_KEY)</label>
        </div>
        <button onClick={runAnalysis} disabled={loading}>{loading ? 'Running simulation...' : 'Run AI Simulation'}</button>
        {simData?.meta && (
          <div className="source-strip">
            <p><strong>Traffic data:</strong> {simData.meta.traffic_source || 'simulation'}{simData.meta.traffic_note ? ` — ${simData.meta.traffic_note}` : ''}</p>
            <p className="muted">Weather uses Open-Meteo (no key). TomTom is for road flow when enabled.</p>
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
                <div className="kpi-card"><p>Temp</p><h4>{simData.weather.temperature_c ?? '--'}° C</h4></div>
                <div className="kpi-card"><p>Rain</p><h4>{simData.weather.rain_mm ?? 0} mm</h4></div>
                <div className="kpi-card"><p>Wind</p><h4>{simData.weather.wind_speed_kmh ?? '--'} km/h</h4></div>
                <div className="kpi-card"><p>Weather source</p><h4>{simData.meta?.weather_source || 'none'}</h4></div>
              </div>
            )}
          </div>
          <div className="panel">
            <h3>Traffic KPI Snapshot</h3>
            {!kpis && <p>Run simulation to generate KPIs.</p>}
            {kpis && (
              <div className="kpi-grid">
                <div className="kpi-card"><p>Average density</p><h4>{kpis.avgDensity}</h4></div>
                <div className="kpi-card"><p>Congested roads</p><h4>{kpis.congestedCount}</h4></div>
                <div className="kpi-card"><p>Watchlist roads</p><h4>{kpis.watchCount}</h4></div>
                <div className="kpi-card"><p>Rerouted vehicles</p><h4>{kpis.rerouted}</h4></div>
              </div>
            )}
          </div>
          <div className="panel">
            <h3>Live Road Conditions</h3>
            {!simData && <p>Run simulation to see traffic status.</p>}
            <div className="road-grid">{roadEntries.map((road) => (
              <div key={road.name} className={`road-card ${road.status}`}>
                <h4>{road.name}</h4><p>Vehicles: {road.vehicle_count}</p><p>Capacity: {road.capacity}</p><p>Density: {road.congestion_index}</p>
              </div>
            ))}</div>
          </div>
          <div className="panel">
            <h3>Behavior Prediction Chain</h3>
            {!predictions && <p>Behavior chain appears after simulation.</p>}
            <ul className="chain-list">{predictions?.chain_reaction?.map((item) => <li key={item}>{item}</li>)}</ul>
            {predictions && <p className="reason-tag">Reason: {predictions.reason}</p>}
          </div>
          <div className="panel">
            <h3>Congestion Trend (Next 20 mins)</h3>
            {!simData && <p>No timeline yet.</p>}
            {simData?.timeline?.length > 0 && (
              <div className="trend-wrap">{simData.timeline.map((point) => (
                <div key={point.minute} className="trend-col">
                  <span>{point.minute}m</span>
                  <div className="bars">
                    <div className="bar red" style={{ height: `${point.roadA * 45}px` }} />
                    <div className="bar yellow" style={{ height: `${point.roadB * 45}px` }} />
                    <div className="bar green" style={{ height: `${point.roadC * 45}px` }} />
                  </div>
                </div>
              ))}</div>
            )}
          </div>
          <div className="panel">
            <h3>Simulation History (Recent Runs)</h3>
            {history.length === 0 && <p>No history yet.</p>}
            {history.length > 0 && (
              <div className="history-wrap">{history.map((point, index) => (
                <div key={`${point.at}-${index}`} className="history-col">
                  <span className="history-time">{point.at}</span>
                  <div className="history-bars">
                    <div className="bar blue" title={`Avg Density ${point.avg}`} style={{ height: `${Math.max(10, point.avg * 65)}px` }} />
                    <div className="bar red" title={`Rerouted ${point.rerouted}`} style={{ height: `${Math.max(10, Math.min(95, point.rerouted / 2))}px` }} />
                  </div>
                </div>
              ))}</div>
            )}
          </div>
        </section>
      )}

      {page === 'planner' && (
        <section className="panel">
          <h3>Route Planner</h3>
          <p>Source: {source} {'->'} Destination: {destination}</p>
          {!routes && <p>Run simulation to get route recommendations.</p>}
          <div className="route-grid">{routes?.recommended_routes?.map((route) => <RouteCard key={route.name} route={route} />)}</div>
          {routes && (
            <div className="planner-footer">
              <p><strong>Best option:</strong> {routes.best_option}</p>
              <p className="warning">{predictions?.risk?.routeA === 'high risk' ? 'This route may become congested' : 'Traffic manageable'}</p>
              <p>Intent reason: {routes.reason}</p>
              <p>Traffic: {predictions?.traffic_source}{predictions?.traffic_note ? ` (${predictions.traffic_note})` : ''}</p>
              <p>Weather impact: {predictions?.weather_impact || 'n/a'}</p>
              {predictions && (
              <pre className="json-view">
                {JSON.stringify(
                  {
                    routeA: predictions.routeA,
                    routeB: predictions.routeB,
                    routeC: predictions.routeC,
                    reason: predictions.reason,
                    traffic_source: predictions.traffic_source,
                    traffic_note: predictions.traffic_note,
                    weather_impact: predictions.weather_impact,
                  },
                  null,
                  2,
                )}
              </pre>
            )}
            </div>
          )}
        </section>
      )}
    </div>
  )
}

export default App