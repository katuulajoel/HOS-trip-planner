import PropTypes from "prop-types";

const laneY = {
  off_duty: 20,
  sleeper: 60,
  driving: 100,
  on_duty: 140,
};

const laneLabel = {
  off_duty: "Off",
  sleeper: "Sleeper",
  driving: "Driving",
  on_duty: "On duty",
};

const LogChart = ({ segments }) => {
  const width = 720; // 30px per hour
  const height = 180;

  return (
    <svg width="100%" viewBox={`0 0 ${width} ${height}`} style={{ background: "#0d1526", borderRadius: 12 }}>
      {/* grid */}
      {Array.from({ length: 25 }).map((_, idx) => {
        const x = (idx / 24) * width;
        return (
          <line
            key={idx}
            x1={x}
            x2={x}
            y1={10}
            y2={height - 10}
            stroke="#1f2937"
            strokeWidth={idx % 3 === 0 ? 2 : 1}
            opacity={idx % 3 === 0 ? 0.6 : 0.4}
          />
        );
      })}
      {/* lanes */}
      {Object.entries(laneY).map(([key, y]) => (
        <g key={key}>
          <line x1={0} x2={width} y1={y} y2={y} stroke="#243043" strokeWidth={2} />
          <text x={8} y={y - 6} fill="#94a3b8" fontSize="12">
            {laneLabel[key]}
          </text>
        </g>
      ))}
      {/* segments */}
      {segments.map((seg, idx) => {
        const x1 = (seg.start_minutes / 1440) * width;
        const x2 = (seg.end_minutes / 1440) * width;
        const y = laneY[seg.status] ?? laneY.off_duty;
        return (
          <g key={idx}>
            <line x1={x1} x2={x2} y1={y} y2={y} stroke="#8b5cf6" strokeWidth={6} strokeLinecap="round" />
            <text x={x1 + 4} y={y - 10} fill="#e2e8f0" fontSize="12">
              {seg.label}
            </text>
          </g>
        );
      })}
    </svg>
  );
};

const LogsTab = ({ dayLogs }) => {
  return (
    <div>
      {dayLogs.map((log) => (
        <div key={log.date} className="card log-card">
          <div className="log-header">
            <div>Driver Daily Log — {log.date}</div>
            <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
              <span className="status-dot status-driving" /> Driving
              <span className="status-dot status-on-duty" /> On duty
              <span className="status-dot status-off-duty" /> Off duty
            </div>
          </div>
          <LogChart segments={log.segments} />
        </div>
      ))}
    </div>
  );
};

LogsTab.propTypes = {
  dayLogs: PropTypes.array.isRequired,
};

LogChart.propTypes = {
  segments: PropTypes.array.isRequired,
};

export default LogsTab;
