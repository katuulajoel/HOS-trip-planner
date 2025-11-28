import { useEffect, useRef } from "react";
import PropTypes from "prop-types";

const decodePolyline = (str, precision = 5) => {
  // Minimal polyline decoder (returns [lat, lon])
  let index = 0;
  const coordinates = [];
  let lat = 0;
  let lon = 0;
  const factor = Math.pow(10, precision);

  while (index < str.length) {
    let result = 0;
    let shift = 0;
    let b;
    do {
      b = str.charCodeAt(index++) - 63;
      result |= (b & 0x1f) << shift;
      shift += 5;
    } while (b >= 0x20);
    const deltaLat = result & 1 ? ~(result >> 1) : result >> 1;
    lat += deltaLat;

    result = 0;
    shift = 0;
    do {
      b = str.charCodeAt(index++) - 63;
      result |= (b & 0x1f) << shift;
      shift += 5;
    } while (b >= 0x20);
    const deltaLon = result & 1 ? ~(result >> 1) : result >> 1;
    lon += deltaLon;

    coordinates.push([lat / factor, lon / factor]);
  }
  return coordinates;
};

const MapTab = ({ plan }) => {
  const segments = plan.route?.segments || [];
  const totalMiles = plan.summary?.total_distance_miles;
  const mapRef = useRef(null);
  const containerRef = useRef(null);
  const token = import.meta.env.VITE_MAPBOX_TOKEN;

  useEffect(() => {
    if (!token || !plan.route?.segments?.length || !window.mapboxgl) return;
    const withGeometry = segments.filter((s) => s.geometry);
    if (!withGeometry.length) return;

    const mapboxgl = window.mapboxgl;
    mapboxgl.accessToken = token;
    const map = new mapboxgl.Map({
      container: containerRef.current,
      style: "mapbox://styles/mapbox/dark-v11",
      center: [-96, 39],
      zoom: 4,
    });

    map.addControl(new mapboxgl.NavigationControl({ visualizePitch: true }));

    map.on("load", () => {
      const coords = [];
      withGeometry.forEach((seg, idx) => {
        const decoded = decodePolyline(seg.geometry).map(([lat, lon]) => [lon, lat]); // GeoJSON expects [lon, lat]
        coords.push(...decoded);
        map.addSource(`route-${idx}`, {
          type: "geojson",
          data: {
            type: "Feature",
            geometry: { type: "LineString", coordinates: decoded },
          },
        });
        map.addLayer({
          id: `route-line-${idx}`,
          type: "line",
          source: `route-${idx}`,
          paint: {
            "line-color": "#8b5cf6",
            "line-width": 4,
          },
        });
      });

      if (coords.length) {
        const bounds = coords.reduce(
          (b, [lon, lat]) => b.extend([lon, lat]),
          new mapboxgl.LngLatBounds(coords[0], coords[0])
        );
        map.fitBounds(bounds, { padding: 40, duration: 0 });
      }

      const waypoints = plan.route?.waypoints || [];
      waypoints.forEach((wp) => {
        if (typeof wp.lon !== "number" || typeof wp.lat !== "number") return;
        new mapboxgl.Marker({ color: "#14b8a6" })
          .setLngLat([wp.lon, wp.lat])
          .setPopup(new mapboxgl.Popup({ offset: 24 }).setText(wp.label))
          .addTo(map);
      });
    });

    mapRef.current = map;
    return () => {
      map.remove();
    };
  }, [plan, segments, token]);

  return (
    <div className="card">
      <div
        ref={containerRef}
        className="mapbox-container"
        style={{ minHeight: 360, borderRadius: 12, overflow: "hidden" }}
      >
        {!token && <div className="map-placeholder">Add VITE_MAPBOX_TOKEN to render the map.</div>}
        {token && !segments[0]?.geometry && (
          <div className="map-placeholder">Geometry missing (mocked route) — map not drawn.</div>
        )}
      </div>

      <h3 style={{ marginTop: 12 }}>Route</h3>
      <div className="grid-two">
        {segments.map((s, idx) => (
          <div key={idx} className="card" style={{ background: "#0f172a" }}>
            <div style={{ fontSize: 12, color: "#94a3b8" }}>
              {s.from} → {s.to}
            </div>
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
