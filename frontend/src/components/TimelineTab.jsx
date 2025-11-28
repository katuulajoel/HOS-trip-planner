import PropTypes from "prop-types";

const statusLabel = (status) => {
  if (status === "driving") return "Driving";
  if (status === "on_duty") return "On duty";
  if (status === "off_duty") return "Off duty";
  return status;
};

const TimelineTab = ({ events }) => {
  return (
    <div className="card">
      <table className="timeline-table">
        <thead>
          <tr>
            <th>Start</th>
            <th>End</th>
            <th>Status</th>
            <th>Description</th>
            <th>Distance</th>
          </tr>
        </thead>
        <tbody>
          {events.map((e) => (
            <tr key={e.id}>
              <td>{new Date(e.start_time_iso).toLocaleString()}</td>
              <td>{new Date(e.end_time_iso).toLocaleString()}</td>
              <td>
                <span className={`badge ${e.status}`}>{statusLabel(e.status)}</span>
              </td>
              <td>{e.description}</td>
              <td>{e.distance_miles ? `${e.distance_miles} mi` : "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};

TimelineTab.propTypes = {
  events: PropTypes.array.isRequired,
};

export default TimelineTab;
