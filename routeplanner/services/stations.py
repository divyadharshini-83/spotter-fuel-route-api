"""Load the geocoded fuel stations once and keep them in memory."""
import csv
from dataclasses import dataclass
from functools import lru_cache

from django.conf import settings

from .corridor import build_grid


@dataclass
class Station:
    station_id: str
    name: str
    address: str
    city: str
    state: str
    price: float
    lat: float
    lon: float


@dataclass
class StationData:
    stations: list
    grid: dict
    city_index: dict  # (city lower, STATE) -> (lat, lon), used to resolve "City, ST" without any API call


def load_station_data(path):
    stations = []
    city_index = {}
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            try:
                st = Station(
                    station_id=row["id"],
                    name=row["name"],
                    address=row["address"],
                    city=row["city"],
                    state=row["state"],
                    price=float(row["price"]),
                    lat=float(row["lat"]),
                    lon=float(row["lon"]),
                )
            except (KeyError, ValueError):
                continue  # skip rows that could not be geocoded
            stations.append(st)
            city_index.setdefault((st.city.strip().lower(), st.state.strip().upper()), (st.lat, st.lon))
    return StationData(stations, build_grid(stations), city_index)


@lru_cache(maxsize=1)
def get_station_data():
    """Loaded once per process, so requests never touch the CSV."""
    return load_station_data(settings.STATIONS_CSV)
