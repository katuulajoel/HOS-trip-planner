from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import List, Literal, Dict, Any

Status = Literal["off_duty", "sleeper", "driving", "on_duty"]


@dataclass
class RouteSegment:
    """A high-level leg between two waypoints."""

    label: str
    distance_miles: float
    duration_hours: float


@dataclass
class Event:
    start: datetime
    end: datetime
    status: Status
    description: str
    distance_miles: float = 0.0


def _minutes_from_midnight(dt: datetime) -> int:
    return dt.hour * 60 + dt.minute


def _split_by_midnight(event: Event) -> List[Event]:
    """If an event crosses midnight, split into same-status fragments."""
    parts: List[Event] = []
    start = event.start
    end = event.end
    if start.date() == end.date():
        return [event]

    current_start = start
    while current_start.date() != end.date():
        next_midnight = datetime.combine(
            current_start.date() + timedelta(days=1), datetime.min.time(), tzinfo=current_start.tzinfo
        )
        parts.append(
            Event(
                start=current_start,
                end=next_midnight,
                status=event.status,
                description=event.description,
                distance_miles=event.distance_miles,
            )
        )
        current_start = next_midnight

    parts.append(
        Event(
            start=current_start,
            end=end,
            status=event.status,
            description=event.description,
            distance_miles=event.distance_miles,
        )
    )
    return parts


def _build_day_logs(events: List[Event]) -> List[Dict[str, Any]]:
    logs: Dict[str, List[Event]] = {}
    for e in events:
        for fragment in _split_by_midnight(e):
            day = fragment.start.date().isoformat()
            logs.setdefault(day, []).append(fragment)

    day_logs = []
    for day, segments in sorted(logs.items()):
        day_logs.append(
            {
                "date": day,
                "segments": [
                    {
                        "status": seg.status,
                        "start_minutes": _minutes_from_midnight(seg.start),
                        "end_minutes": _minutes_from_midnight(seg.end),
                        "label": seg.description,
                    }
                    for seg in segments
                ],
            }
        )
    return day_logs


def plan_schedule(
    start_time: datetime,
    cycle_hours_used: float,
    route_segments: List[RouteSegment],
    *,
    fuel_stop_every_miles: int = 1000,
    pickup_duration_hours: float = 1.0,
    dropoff_duration_hours: float = 1.0,
    fuel_duration_hours: float = 0.75,
) -> Dict[str, Any]:
    """
    Generate HOS-aware events for the provided route.

    This is a simple, deterministic planner that enforces:
    - 11h driving limit between 10h off-duty periods
    - 14h window from first on-duty
    - 30m break after 8h driving
    - 70h/8-day cycle limit
    - Fuel every `fuel_stop_every_miles`
    """

    events: List[Event] = []
    now = start_time
    cycle_remaining = max(0.0, 70.0 - cycle_hours_used)

    drive_used_today = 0.0
    drive_since_break = 0.0
    remaining_11 = 11.0
    day_anchor = now
    remaining_14 = 14.0

    cumulative_miles = 0.0
    next_fuel_threshold = fuel_stop_every_miles

    def add_block(status: Status, hours: float, description: str, distance: float = 0.0) -> None:
        nonlocal now, drive_used_today, drive_since_break, remaining_11, remaining_14, cycle_remaining, day_anchor
        if hours <= 0:
            return

        start = now
        end = now + timedelta(hours=hours)
        events.append(Event(start=start, end=end, status=status, description=description, distance_miles=distance))
        now = end

        if status in ("driving", "on_duty"):
            cycle_remaining -= hours
            hours_since_anchor = (now - day_anchor).total_seconds() / 3600.0
            remaining_14 = max(0.0, 14.0 - hours_since_anchor)

        if status == "driving":
            remaining_11 = max(0.0, remaining_11 - hours)
            drive_used_today += hours
            drive_since_break += hours

    def reset_day() -> None:
        nonlocal drive_used_today, drive_since_break, remaining_11, remaining_14, day_anchor
        drive_used_today = 0.0
        drive_since_break = 0.0
        remaining_11 = 11.0
        day_anchor = now
        remaining_14 = 14.0

    def ensure_legal_before_driving() -> None:
        nonlocal drive_since_break, remaining_11, remaining_14, cycle_remaining
        if cycle_remaining <= 0:
            return

        if drive_since_break >= 8.0:
            add_block("off_duty", 0.5, "30-min break (after 8h driving)")
            drive_since_break = 0.0

        hours_since_anchor = (now - day_anchor).total_seconds() / 3600.0
        if remaining_11 <= 0 or hours_since_anchor >= 14.0:
            add_block("off_duty", 10.0, "10-hour reset")
            reset_day()

    # Walk route segments, inserting fuel stops and pickup/dropoff
    planned_chunks: List[RouteSegment] = []

    for idx, segment in enumerate(route_segments):
        remaining_miles = segment.distance_miles
        remaining_hours = segment.duration_hours

        while remaining_miles > 0:
            miles_to_fuel = next_fuel_threshold - cumulative_miles
            if miles_to_fuel <= 0:
                # Already at/over threshold; add fuel stop then continue
                planned_chunks.append(
                    RouteSegment(label="Fuel stop", distance_miles=0.0, duration_hours=fuel_duration_hours)
                )
                cumulative_miles = next_fuel_threshold
                next_fuel_threshold += fuel_stop_every_miles
                continue

            chunk_miles = min(remaining_miles, miles_to_fuel)
            ratio = chunk_miles / segment.distance_miles if segment.distance_miles else 0
            chunk_hours = segment.duration_hours * ratio

            planned_chunks.append(
                RouteSegment(label=segment.label if chunk_miles == segment.distance_miles else f"{segment.label} (partial)",
                             distance_miles=chunk_miles,
                             duration_hours=chunk_hours)
            )

            remaining_miles -= chunk_miles
            remaining_hours -= chunk_hours
            cumulative_miles += chunk_miles

            if cumulative_miles >= next_fuel_threshold and remaining_miles > 0:
                planned_chunks.append(
                    RouteSegment(label="Fuel stop", distance_miles=0.0, duration_hours=fuel_duration_hours)
                )
                next_fuel_threshold += fuel_stop_every_miles

        if idx == 0:
            planned_chunks.append(RouteSegment(label="Pickup - on duty", distance_miles=0.0, duration_hours=pickup_duration_hours))
        else:
            planned_chunks.append(RouteSegment(label="Dropoff - on duty", distance_miles=0.0, duration_hours=dropoff_duration_hours))

    # Schedule execution of chunks with HOS enforcement
    for chunk in planned_chunks:
        if cycle_remaining <= 0:
            break

        if chunk.label in {"Fuel stop", "Pickup - on duty", "Dropoff - on duty"}:
            add_block("on_duty", chunk.duration_hours, chunk.label)
            continue

        # Driving chunk
        remaining_chunk_hours = chunk.duration_hours
        remaining_chunk_miles = chunk.distance_miles
        while remaining_chunk_hours > 0 and cycle_remaining > 0:
            ensure_legal_before_driving()
            if cycle_remaining <= 0:
                break

            hours_since_anchor = (now - day_anchor).total_seconds() / 3600.0
            remaining_14 = max(0.0, 14.0 - hours_since_anchor)

            allowed = min(remaining_chunk_hours, remaining_11, remaining_14, cycle_remaining)
            if allowed <= 0:
                add_block("off_duty", 10.0, "10-hour reset")
                reset_day()
                continue

            miles_for_allowed = 0.0
            if chunk.duration_hours > 0:
                miles_for_allowed = chunk.distance_miles * (allowed / chunk.duration_hours)

            add_block("driving", allowed, chunk.label, distance=miles_for_allowed)
            remaining_chunk_hours -= allowed
            remaining_chunk_miles -= miles_for_allowed

    total_distance = sum(e.distance_miles for e in events)
    total_drive_hours = sum((e.end - e.start).total_seconds() / 3600.0 for e in events if e.status == "driving")
    total_on_duty = sum((e.end - e.start).total_seconds() / 3600.0 for e in events if e.status in {"driving", "on_duty"})
    arrival_time = events[-1].end if events else start_time

    day_logs = _build_day_logs(events)

    serialized_events = [
        {
            "id": idx + 1,
            "start_time_iso": e.start.isoformat(),
            "end_time_iso": e.end.isoformat(),
            "status": e.status,
            "description": e.description,
            "distance_miles": round(e.distance_miles, 1),
        }
        for idx, e in enumerate(events)
    ]

    return {
        "summary": {
            "total_distance_miles": round(total_distance, 1),
            "total_drive_hours": round(total_drive_hours, 2),
            "total_on_duty_hours": round(total_on_duty, 2),
            "arrival_time_iso": arrival_time.isoformat(),
            "cycle_hours_ending": round(70.0 - cycle_remaining, 2),
            "num_days": len({e.start.date() for e in events}),
        },
        "events": serialized_events,
        "day_logs": day_logs,
    }
