import { useMemo, useState } from "react";
import axios from "axios";
import TripForm from "./components/TripForm";
import TimelineTab from "./components/TimelineTab";
import LogsTab from "./components/LogsTab";
import MapTab from "./components/MapTab";

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

function App() {
  const [activeTab, setActiveTab] = useState("map");
  const [plan, setPlan] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (payload) => {
    setError("");
    if (payload.cycle_hours_used >= 70) {
      setError("Cycle hours used must be below 70 to plan a legal trip.");
      return;
    }
    setLoading(true);
    try {
      const res = await axios.post(`${API_BASE}/api/plan_trip/`, payload);
      setPlan(res.data);
      setActiveTab("map");
    } catch (err) {
      setError(err.response?.data?.errors?.join(", ") || err.message);
    } finally {
      setLoading(false);
    }
  };

  const summaryCards = useMemo(() => {
    if (!plan?.summary) return [];
    const s = plan.summary;
    return [
      { label: "Distance", value: `${s.total_distance_miles} mi` },
      { label: "Drive time", value: `${s.total_drive_hours} h` },
      { label: "On duty", value: `${s.total_on_duty_hours} h` },
      { label: "Arrival", value: new Date(s.arrival_time_iso).toLocaleString() },
      { label: "Cycle ending", value: `${s.cycle_hours_ending} h` },
      { label: "Days", value: s.num_days },
    ];
  }, [plan]);

  return (
    <div className="app-shell">
      <div className="panel">
        <h2>Trip Setup</h2>
        <TripForm onSubmit={handleSubmit} loading={loading} />
        {error && <p style={{ color: "#f87171" }}>{error}</p>}
        {summaryCards.length > 0 && (
          <div className="grid-two" style={{ marginTop: 14 }}>
            {summaryCards.map((card) => (
              <div className="card" key={card.label}>
                <div style={{ color: "#94a3b8", fontSize: 12 }}>{card.label}</div>
                <div style={{ fontSize: 18, fontWeight: 600 }}>{card.value}</div>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="panel">
        <div className="tabs">
          <button className={`tab ${activeTab === "map" ? "active" : ""}`} onClick={() => setActiveTab("map")}>
            Map
          </button>
          <button
            className={`tab ${activeTab === "timeline" ? "active" : ""}`}
            onClick={() => setActiveTab("timeline")}
          >
            Timeline
          </button>
          <button className={`tab ${activeTab === "logs" ? "active" : ""}`} onClick={() => setActiveTab("logs")}>
            Daily Logs
          </button>
        </div>

        {!plan && <div className="map-placeholder">Fill the form to generate a plan</div>}
        {plan && activeTab === "map" && <MapTab plan={plan} />}
        {plan && activeTab === "timeline" && <TimelineTab events={plan.events} />}
        {plan && activeTab === "logs" && <LogsTab dayLogs={plan.day_logs} />}
      </div>
    </div>
  );
}

export default App;
