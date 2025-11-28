import PropTypes from "prop-types";

const MapTab = ({ plan }) => {
  const segments = plan.route?.segments || [];
  const totalMiles = plan.summary?.total_distance_miles;

  return (
    <div className="card">
      <div className="map-placeholder">
        {plan.route?.segments?.[0]?.geometry ? (
          <span>Map preview disabled here — Mapbox polyline ready via geometry</span>
        ) : (
          <span>Add your Mapbox token to render the live map (uses polyline in response)</span>
        )}
      </div>

      <h3 style={{ marginTop: 12 }}>Route</h3>
      <div className="grid-two">
        {segments.map((s, idx) => (
          <div key={idx} className="card" style={{ background: "#0f172a" }}>
            <div style={{ fontSize: 12, color: "#94a3b8" }}>{s.from} → {s.to}</div>
            <div style={{ fontWeight: 600, fontSize: 18 }}>{s.distance_miles.toFixed(1)} mi</div>
            <div style={{ color: "#94a3b8", fontSize: 13 }}>{s.duration_hours.toFixed(2)} hrs</div>
          </div>
        ))}
      </div>
      {totalMiles && (
        <p style={{ color: "#94a3b8", marginTop: 10 }}>
          Fuel stops inserted every 1000 miles automatically. Total distance: {totalMiles} mi.
        </p>
      )}
    </div>
  );
};

MapTab.propTypes = {
  plan: PropTypes.object,
};

export default MapTab;
