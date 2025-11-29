import { useEffect, useMemo, useState } from "react";

const defaultStart = new Date().toISOString().slice(0, 16);
const MAPBOX_TOKEN = import.meta.env.VITE_MAPBOX_TOKEN;

const LocationInput = ({ label, value, onSelect, placeholder = "Search location" }) => {
  const [query, setQuery] = useState(value.place_name || value.label || value.query || "");
  const [suggestions, setSuggestions] = useState([]);
  const [loading, setLoading] = useState(false);
  const [showList, setShowList] = useState(false);

  useEffect(() => {
    setQuery(value.place_name || value.label || value.query || "");
  }, [value]);

  useEffect(() => {
    if (!showList || !MAPBOX_TOKEN || query.trim().length < 3) {
      setSuggestions([]);
      return;
    }
    const controller = new AbortController();
    const timeout = setTimeout(() => {
      setLoading(true);
      fetch(
        `https://api.mapbox.com/geocoding/v5/mapbox.places/${encodeURIComponent(query)}.json?autocomplete=true&limit=5&access_token=${MAPBOX_TOKEN}`,
        { signal: controller.signal }
      )
        .then((res) => res.json())
        .then((data) => {
          setSuggestions(data.features || []);
        })
        .catch(() => {})
        .finally(() => setLoading(false));
    }, 250);
    return () => {
      clearTimeout(timeout);
      controller.abort();
    };
  }, [query, showList]);

  const handleSelect = (feature) => {
    onSelect({
      label: feature.text,
      place_name: feature.place_name,
      lat: feature.center?.[1],
      lon: feature.center?.[0],
    });
    setSuggestions([]);
    setQuery(feature.place_name || feature.text);
    setShowList(false);
  };

  return (
    <div className="input-group">
      <label>{label}</label>
      <input
        value={query}
        onChange={(e) => {
          setQuery(e.target.value);
          onSelect({ query: e.target.value });
          setShowList(true);
        }}
        placeholder={placeholder}
        onFocus={() => setShowList(true)}
        onBlur={() => setTimeout(() => setShowList(false), 100)}
        required
      />
      {loading && <div style={{ color: "#94a3b8", fontSize: 12 }}>Searching…</div>}
      {showList && suggestions.length > 0 && (
        <div className="suggestions">
          {suggestions.map((feat) => (
            <div key={feat.id} className="suggestion-item" onMouseDown={() => handleSelect(feat)}>
              <div style={{ fontWeight: 600 }}>{feat.text}</div>
              <div style={{ color: "#94a3b8", fontSize: 12 }}>{feat.place_name}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

const TripForm = ({ onSubmit, loading }) => {
  const [currentLoc, setCurrentLoc] = useState({});
  const [pickupLoc, setPickupLoc] = useState({});
  const [dropoffLoc, setDropoffLoc] = useState({});
  const [startTime, setStartTime] = useState(defaultStart);
  const [cycleHours, setCycleHours] = useState(0);

  const payloadLocations = useMemo(
    () => ({
      current_location: currentLoc,
      pickup_location: pickupLoc,
      dropoff_location: dropoffLoc,
    }),
    [currentLoc, pickupLoc, dropoffLoc]
  );

  const handleSubmit = (e) => {
    e.preventDefault();
    onSubmit({
      ...payloadLocations,
      start_time_iso: new Date(startTime).toISOString(),
      cycle_hours_used: Number(cycleHours),
    });
  };

  return (
    <form onSubmit={handleSubmit}>
      <LocationInput label="Current location" value={currentLoc} onSelect={setCurrentLoc} />
      <LocationInput label="Pickup" value={pickupLoc} onSelect={setPickupLoc} />
      <LocationInput label="Dropoff" value={dropoffLoc} onSelect={setDropoffLoc} />
      <div className="input-group">
        <label>Start time</label>
        <input type="datetime-local" value={startTime} onChange={(e) => setStartTime(e.target.value)} required />
      </div>
      <div className="input-group">
        <label>Cycle hours used (0-70)</label>
        <input
          type="number"
          min="0"
          max="70"
          value={cycleHours}
          onChange={(e) => setCycleHours(e.target.value)}
          required
        />
      </div>
      <button type="submit" className="primary" disabled={loading}>
        {loading ? "Generating..." : "Generate plan"}
      </button>
    </form>
  );
};

export default TripForm;
