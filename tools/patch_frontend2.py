from pathlib import Path

p = Path(__file__).resolve().parents[1] / "frontend" / "src" / "App.jsx"
t = p.read_text(encoding="utf-8").replace("\r\n", "\n")

if "useRealtime" in t and "const [useRealtime" not in t:
    t = t.replace(
        "  const [autoRefresh, setAutoRefresh] = useState(true)\n  const [history, setHistory] = useState([])",
        "  const [autoRefresh, setAutoRefresh] = useState(true)\n  const [useRealtime, setUseRealtime] = useState(false)\n  const [history, setHistory] = useState([])",
    )

if "use_realtime" not in t:
    t = t.replace(
        "const payload = { source, destination, scenario, time, reroute_percent: reroutePercent }",
        "const payload = { source, destination, scenario, time, reroute_percent: reroutePercent, use_realtime: useRealtime }",
    )

if ", useRealtime])" not in t:
    t = t.replace(
        "[page, autoRefresh, source, destination, scenario, time, reroutePercent])",
        "[page, autoRefresh, source, destination, scenario, time, reroutePercent, useRealtime])",
    )

p.write_text(t, encoding="utf-8")
print("done")
