"""Turn user input into coordinates without calling an API when possible.

Accepted formats:
  "41.8781,-87.6298"        latitude,longitude
  "Chicago, IL"             looked up in our own station city table (no API call)
  anything else             optional online geocoding with Nominatim (one extra call)
"""
import re
from dataclasses import dataclass

import requests

LATLON = re.compile(r"^\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*$")
CITY_ST = re.compile(r"^\s*(.+?)\s*,\s*([A-Za-z]{2})\s*$")

# rough box around the contiguous USA
US_LAT = (24.0, 50.0)
US_LON = (-125.0, -66.5)


class LocationError(ValueError):
    pass


@dataclass
class Location:
    lat: float
    lon: float
    label: str
    source: str


def inside_usa(lat, lon):
    return US_LAT[0] <= lat <= US_LAT[1] and US_LON[0] <= lon <= US_LON[1]


def resolve_location(text, city_index, allow_online=True, user_agent="spotter-route-assessment"):
    text = (text or "").strip()
    if not text:
        raise LocationError("Location is empty.")

    m = LATLON.match(text)
    if m:
        lat, lon = float(m.group(1)), float(m.group(2))
        loc = Location(lat, lon, text, "coordinates")
    else:
        loc = None
        m = CITY_ST.match(text)
        if m:
            key = (m.group(1).strip().lower(), m.group(2).upper())
            if key in city_index:
                lat, lon = city_index[key]
                loc = Location(lat, lon, text, "station city table")
        if loc is None:
            if not allow_online:
                raise LocationError(f"Could not find '{text}'. Use 'City, ST' or 'lat,lon'.")
            loc = _geocode_online(text, user_agent)

    if not inside_usa(loc.lat, loc.lon):
        raise LocationError(f"'{text}' is not inside the contiguous USA.")
    return loc


def _geocode_online(text, user_agent):
    try:
        resp = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": text, "format": "json", "limit": 1, "countrycodes": "us"},
            headers={"User-Agent": user_agent},
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
    except requests.RequestException as exc:
        raise LocationError(f"Geocoding service failed: {exc}") from exc
    if not data:
        raise LocationError(f"Could not find '{text}' in the USA.")
    return Location(float(data[0]["lat"]), float(data[0]["lon"]), data[0].get("display_name", text), "nominatim")
