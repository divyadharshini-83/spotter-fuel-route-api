"""One call to a free routing API: get the driving route between two points."""
from dataclasses import dataclass

import requests

METERS_PER_MILE = 1609.344


class RoutingError(RuntimeError):
    pass


@dataclass
class RouteResult:
    points: list            # [(lat, lon), ...]
    distance_miles: float
    duration_hours: float


def fetch_route(start, finish, provider="osrm", ors_api_key="", timeout=25):
    """start and finish are (lat, lon). Exactly ONE HTTP request is made."""
    if provider == "ors":
        return _fetch_ors(start, finish, ors_api_key, timeout)
    return _fetch_osrm(start, finish, timeout)


def _fetch_osrm(start, finish, timeout):
    # Public OSRM demo server: free, no key, fine for an assessment (not for production load).
    url = f"https://router.project-osrm.org/route/v1/driving/{start[1]},{start[0]};{finish[1]},{finish[0]}"
    try:
        resp = requests.get(url, params={"overview": "full", "geometries": "geojson"}, timeout=timeout)
        resp.raise_for_status()
        data = resp.json()
    except requests.RequestException as exc:
        raise RoutingError(f"Routing service failed: {exc}") from exc
    if data.get("code") != "Ok" or not data.get("routes"):
        raise RoutingError(f"Routing service returned: {data.get('code')} {data.get('message', '')}")
    route = data["routes"][0]
    points = [(lat, lon) for lon, lat in route["geometry"]["coordinates"]]
    return RouteResult(points, route["distance"] / METERS_PER_MILE, route["duration"] / 3600)


def _fetch_ors(start, finish, api_key, timeout):
    if not api_key:
        raise RoutingError("ROUTING_PROVIDER=ors needs ORS_API_KEY in your .env file.")
    try:
        resp = requests.post(
            "https://api.openrouteservice.org/v2/directions/driving-car/geojson",
            json={"coordinates": [[start[1], start[0]], [finish[1], finish[0]]]},
            headers={"Authorization": api_key},
            timeout=timeout,
        )
        resp.raise_for_status()
        data = resp.json()
    except requests.RequestException as exc:
        raise RoutingError(f"Routing service failed: {exc}") from exc
    feature = data["features"][0]
    summary = feature["properties"]["summary"]
    points = [(lat, lon) for lon, lat in feature["geometry"]["coordinates"]]
    return RouteResult(points, summary["distance"] / METERS_PER_MILE, summary["duration"] / 3600)
