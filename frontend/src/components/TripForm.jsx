import { useState } from "react";

const defaultStart = new Date().toISOString().slice(0, 16);

const TripForm = ({ onSubmit, loading }) => {
  const [form, setForm] = useState({
    current_location: "Chicago, IL",
    pickup_location: "Dallas, TX",
    dropoff_location: "Atlanta, GA",
    start_time_iso: defaultStart,
    cycle_hours_used: 20,
  });

  const handleChange = (e) => {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    onSubmit({
      ...form,
      cycle_hours_used: Number(form.cycle_hours_used),
      start_time_iso: new Date(form.start_time_iso).toISOString(),
    });
  };

  return (
    <form onSubmit={handleSubmit}>
      <div className="input-group">
        <label>Current location</label>
        <input name="current_location" value={form.current_location} onChange={handleChange} required />
      </div>
      <div className="input-group">
        <label>Pickup</label>
        <input name="pickup_location" value={form.pickup_location} onChange={handleChange} required />
      </div>
      <div className="input-group">
        <label>Dropoff</label>
        <input name="dropoff_location" value={form.dropoff_location} onChange={handleChange} required />
      </div>
      <div className="input-group">
        <label>Start time</label>
        <input type="datetime-local" name="start_time_iso" value={form.start_time_iso} onChange={handleChange} required />
      </div>
      <div className="input-group">
        <label>Cycle hours used (0-70)</label>
        <input
          type="number"
          min="0"
          max="70"
          name="cycle_hours_used"
          value={form.cycle_hours_used}
          onChange={handleChange}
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
