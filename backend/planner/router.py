import os
import random
from typing import Dict, Any, List, Tuple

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
    return lon, lat  # return (lon, lat)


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


def compute_route(current_location: str, pickup_location: str, dropoff_location: str) -> Dict[str, Any]:
    """
    Try to compute a real route using Mapbox; if MAPBOX_TOKEN is absent or calls fail,
    return a deterministic mocked route with synthetic geometry.
    """
    token = os.environ.get("MAPBOX_TOKEN")
    segments: List[Dict[str, Any]] = []

    if token:
        try:
            current_coords = _geocode_mapbox(current_location, token)
            pickup_coords = _geocode_mapbox(pickup_location, token)
            dropoff_coords = _geocode_mapbox(dropoff_location, token)

            first_leg = _directions_mapbox([current_coords, pickup_coords], token)
            second_leg = _directions_mapbox([pickup_coords, dropoff_coords], token)

            segments.append(
                {
                    "from": current_location,
                    "to": pickup_location,
                    "label": f"Drive to pickup ({current_location} → {pickup_location})",
                    "distance_miles": first_leg["distance"] * MILES_PER_METER,
                    "duration_hours": first_leg["duration"] * HOURS_PER_SECOND,
                    "geometry": first_leg.get("geometry"),
                }
            )
            segments.append(
                {
                    "from": pickup_location,
                    "to": dropoff_location,
                    "label": f"Drive to dropoff ({pickup_location} → {dropoff_location})",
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
                    {"label": "Start", "lat": current_coords[1], "lon": current_coords[0]},
                    {"label": "Pickup", "lat": pickup_coords[1], "lon": pickup_coords[0]},
                    {"label": "Dropoff", "lat": dropoff_coords[1], "lon": dropoff_coords[0]},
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

    leg1_miles = _mock_leg_distance(current_location + pickup_location, 300, 900)
    leg2_miles = _mock_leg_distance(pickup_location + dropoff_location, 400, 1100)
    avg_speed_mph = 55.0

    start_coord = pseudo_coord(current_location)
    pickup_coord = pseudo_coord(pickup_location)
    dropoff_coord = pseudo_coord(dropoff_location)
    geom1 = _encode_polyline([start_coord, pickup_coord])
    geom2 = _encode_polyline([pickup_coord, dropoff_coord])

    segments.append(
        {
            "from": current_location,
            "to": pickup_location,
            "label": f"Drive to pickup ({current_location} → {pickup_location})",
            "distance_miles": float(leg1_miles),
            "duration_hours": float(leg1_miles / avg_speed_mph),
            "geometry": geom1,
        }
    )
    segments.append(
        {
            "from": pickup_location,
            "to": dropoff_location,
            "label": f"Drive to dropoff ({pickup_location} → {dropoff_location})",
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
