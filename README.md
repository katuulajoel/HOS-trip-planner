# Spotter Trip Planner (assessment)

Django + React app that builds a HOS-compliant trip plan from current / pickup / dropoff + cycle hours. Backend returns route + events + per-day logs; frontend renders form, timeline, and FMCSA-style log lines.

## Quick start

### Backend
```bash
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 0.0.0.0:8000
```

Optional: set a Mapbox token to get real routes and polylines (otherwise a deterministic mock distance is used).
```bash
export MAPBOX_TOKEN=your_token_here
```

### Frontend
```bash
cd frontend
npm install
npm run dev   # Vite dev server on 5173
```

You can point the frontend at a remote backend with `VITE_API_BASE` (defaults to `http://localhost:8000`).
```bash
VITE_API_BASE=https://your-backend.example.com npm run dev
```

## API contract
- `POST /api/plan_trip/`
- Request:
```json
{
  "current_location": "Chicago, IL",
  "pickup_location": "Dallas, TX",
  "dropoff_location": "Atlanta, GA",
  "start_time_iso": "2025-11-27T08:00:00Z",
  "cycle_hours_used": 20
}
```
- Response: summary, events (timeline), day_logs (for SVG ELD lines), and route segments (distance/duration, polyline if Mapbox is used).

## Notes on HOS logic
- 11h driving, 14h window, 30m break after 8h driving, 70h/8-day cycle.
- Auto 10h reset when 11h or 14h is hit.
- Fuel stop added every 1000 miles (on-duty ~45m), pickup/dropoff 1h each (on-duty).
- Planner walks route segments, slices by fuel thresholds, and enforces limits while scheduling.

## Files worth a look
- Backend logic: `backend/planner/scheduler.py`, `backend/planner/router.py`, `backend/planner/views.py`
- Frontend UI: `frontend/src/App.jsx`, components in `frontend/src/components/`
- Styling: `frontend/src/styles/global.css`

## Deployment tips
- Backend: Deploy Django + DRF anywhere (Render/Fly/Railway). Set `DJANGO_ALLOWED_HOSTS` and `MAPBOX_TOKEN`.
- Frontend: Deploy Vite build to Vercel/Netlify. Set `VITE_API_BASE` to the backend URL.
