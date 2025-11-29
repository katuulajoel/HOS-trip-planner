from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List

from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from .router import compute_route
from .scheduler import RouteSegment, plan_schedule


def _parse_datetime(value: str) -> datetime:
    cleaned = value
    if cleaned.endswith("Z"):
        cleaned = cleaned.replace("Z", "+00:00")
    dt = datetime.fromisoformat(cleaned)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _validate_request(data: Dict[str, Any]) -> List[str]:
    required = [
        "current_location",
        "pickup_location",
        "dropoff_location",
        "start_time_iso",
        "cycle_hours_used",
    ]
    missing = [field for field in required if field not in data]
    errors: List[str] = []
    if missing:
        errors.append(f"Missing fields: {', '.join(missing)}")
    try:
        float(data.get("cycle_hours_used", 0))
    except (TypeError, ValueError):
        errors.append("cycle_hours_used must be a number")
    try:
        _parse_datetime(data.get("start_time_iso", ""))
    except Exception:
        errors.append("start_time_iso must be an ISO8601 string")
    return errors


@api_view(["POST"])
def plan_trip(request):
    errors = _validate_request(request.data)
    if errors:
        return Response({"errors": errors}, status=status.HTTP_400_BAD_REQUEST)

    current_location = request.data["current_location"]
    pickup_location = request.data["pickup_location"]
    dropoff_location = request.data["dropoff_location"]
    start_time = _parse_datetime(request.data["start_time_iso"])
    cycle_hours_used = float(request.data["cycle_hours_used"])
    if cycle_hours_used >= 70:
        return Response({"errors": ["No cycle hours remaining (70/8 reached). Enter a lower value."]},
                        status=status.HTTP_400_BAD_REQUEST)

    route_data = compute_route(current_location, pickup_location, dropoff_location)
    # Debug: ensure we got both legs (uncomment to inspect)
    # import logging; logging.warning("Route segments: %s", route_data.get("segments"))
    route_segments = [
        RouteSegment(
            label=segment["label"],
            distance_miles=float(segment["distance_miles"]),
            duration_hours=float(segment["duration_hours"]),
        )
        for segment in route_data["segments"]
    ]

    schedule = plan_schedule(start_time=start_time, cycle_hours_used=cycle_hours_used, route_segments=route_segments)

    return Response(
        {
            "summary": schedule["summary"],
            "events": schedule["events"],
            "day_logs": schedule["day_logs"],
            "route": route_data,
        }
    )
