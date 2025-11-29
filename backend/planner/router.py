import os
import random
from typing import Dict, Any, List, Tuple, Optional

import requests

MILES_PER_METER = 0.000621371
HOURS_PER_SECOND = 1 / 3600


def _encode_polyline(coords: List[Tuple[float, float]], precision: int = 5) -> str:
    """Encode a list of (lon, lat) pairs into a polyline string."""
    factor = 10**precision
    output = []
    prev_lat = 0
    prev_lon = 0
    for lon, lat in coords:
        lat = int(round(lat * factor))
        lon = int(round(lon * factor))
        d_lat = lat - prev_lat
        d_lon = lon - prev_lon
        prev_lat = lat
        prev_lon = lon
        for value in (d_lat, d_lon):
            value = ~(value << 1) if value < 0 else value << 1
            while value >= 0x20:
                output.append(chr((0x20 | (value & 0x1F)) + 63))
                value >>= 5
            output.append(chr(value + 63))
    return "".join(output)


def _geocode_mapbox(query: str, token: str) -> Tuple[float, float]:
    url = f"https://api.mapbox.com/geocoding/v5/mapbox.places/{query}.json"
    resp = requests.get(url, params={"access_token": token, "limit": 1})
    resp.raise_for_status()
    data = resp.json()
    features = data.get("features") or []
    if not features:
        raise ValueError(f"No geocode result for {query}")
    lon, lat = features[0]["center"]
    return lon, lat  # (lon, lat)


def _directions_mapbox(coords: List[Tuple[float, float]], token: str) -> Dict[str, Any]:
    # Mapbox expects lon,lat pairs separated by semicolons
    coord_str = ";".join([f"{lon},{lat}" for lon, lat in coords])
    url = f"https://api.mapbox.com/directions/v5/mapbox/driving/{coord_str}"
    resp = requests.get(
        url,
        params={"access_token": token, "overview": "full", "geometries": "polyline"},
    )
    resp.raise_for_status()
    data = resp.json()
    routes = data.get("routes") or []
    if not routes:
        raise ValueError("No route found")
    return routes[0]


def _mock_leg_distance(label_seed: str, minimum: int, maximum: int) -> float:
    random.seed(label_seed)
    return float(random.randint(minimum, maximum))


def _label_and_coords(value: Any) -> Tuple[str, Optional[Tuple[float, float]]]:
    """Extract a label and optional (lon, lat) tuple from a string or dict."""
    coords: Optional[Tuple[float, float]] = None
    if isinstance(value, dict):
        label = (
            value.get("label")
            or value.get("place_name")
            or value.get("name")
            or value.get("query")
            or ""
        )
        lat = value.get("lat") or value.get("latitude")
        lon = value.get("lon") or value.get("longitude")
        if lat is not None and lon is not None:
            try:
                coords = (float(lon), float(lat))
            except (TypeError, ValueError):
                coords = None
    else:
        label = str(value)
    return label or "Unknown", coords


def compute_route(current_location: Any, pickup_location: Any, dropoff_location: Any) -> Dict[str, Any]:
    """
    Try to compute a real route using Mapbox; if MAPBOX_TOKEN is absent or calls fail,
    return a deterministic mocked route with synthetic geometry.
    Accepts either raw strings or dicts containing `label` and `lat`/`lon`.
    """
    token = os.environ.get("MAPBOX_TOKEN")
    segments: List[Dict[str, Any]] = []

    cur_label, cur_coords = _label_and_coords(current_location)
    pick_label, pick_coords = _label_and_coords(pickup_location)
    drop_label, drop_coords = _label_and_coords(dropoff_location)

    if token:
        try:
            # If coords are provided, skip geocode; otherwise geocode.
            if cur_coords is None:
                cur_coords = _geocode_mapbox(cur_label, token)
            if pick_coords is None:
                pick_coords = _geocode_mapbox(pick_label, token)
            if drop_coords is None:
                drop_coords = _geocode_mapbox(drop_label, token)

            first_leg = _directions_mapbox([cur_coords, pick_coords], token)
            second_leg = _directions_mapbox([pick_coords, drop_coords], token)

            segments.append(
                {
                    "from": cur_label,
                    "to": pick_label,
                    "label": f"Drive to pickup ({cur_label} → {pick_label})",
                    "distance_miles": first_leg["distance"] * MILES_PER_METER,
                    "duration_hours": first_leg["duration"] * HOURS_PER_SECOND,
                    "geometry": first_leg.get("geometry"),
                }
            )
            segments.append(
                {
                    "from": pick_label,
                    "to": drop_label,
                    "label": f"Drive to dropoff ({pick_label} → {drop_label})",
                    "distance_miles": second_leg["distance"] * MILES_PER_METER,
                    "duration_hours": second_leg["duration"] * HOURS_PER_SECOND,
                    "geometry": second_leg.get("geometry"),
                }
            )

            total_distance = sum(s["distance_miles"] for s in segments)

            return {
                "segments": segments,
                "total_distance_miles": total_distance,
                "waypoints": [
                    {"label": "Start", "lat": cur_coords[1], "lon": cur_coords[0]},
                    {"label": "Pickup", "lat": pick_coords[1], "lon": pick_coords[0]},
                    {"label": "Dropoff", "lat": drop_coords[1], "lon": drop_coords[0]},
                ],
            }
        except Exception:
            # Fall back to mocked values if Mapbox calls fail
            pass

    # Mocked fallback: deterministic pseudo distances + pseudo geometry so frontend can render.
    def pseudo_coord(label: str) -> Tuple[float, float]:
        seed = sum(ord(c) for c in label)
        random.seed(seed)
        lat = 25 + random.random() * 24  # 25..49
        lon = -124 + random.random() * 57  # -124..-67
        return (lon, lat)

    leg1_miles = _mock_leg_distance(cur_label + pick_label, 300, 900)
    leg2_miles = _mock_leg_distance(pick_label + drop_label, 400, 1100)
    avg_speed_mph = 55.0

    start_coord = cur_coords or pseudo_coord(cur_label)
    pickup_coord = pick_coords or pseudo_coord(pick_label)
    dropoff_coord = drop_coords or pseudo_coord(drop_label)
    geom1 = _encode_polyline([start_coord, pickup_coord])
    geom2 = _encode_polyline([pickup_coord, dropoff_coord])

    segments.append(
        {
            "from": cur_label,
            "to": pick_label,
            "label": f"Drive to pickup ({cur_label} → {pick_label})",
            "distance_miles": float(leg1_miles),
            "duration_hours": float(leg1_miles / avg_speed_mph),
            "geometry": geom1,
        }
    )
    segments.append(
        {
            "from": pick_label,
            "to": drop_label,
            "label": f"Drive to dropoff ({pick_label} → {drop_label})",
            "distance_miles": float(leg2_miles),
            "duration_hours": float(leg2_miles / avg_speed_mph),
            "geometry": geom2,
        }
    )

    return {
        "segments": segments,
        "total_distance_miles": leg1_miles + leg2_miles,
        "waypoints": [
            {"label": "Start", "lat": start_coord[1], "lon": start_coord[0]},
            {"label": "Pickup", "lat": pickup_coord[1], "lon": pickup_coord[0]},
            {"label": "Dropoff", "lat": dropoff_coord[1], "lon": dropoff_coord[0]},
        ],
    }
