"""Find fuel stations that lie close to a route (pure Python, no Django)."""
import math

from .geo import haversine_miles

GRID_DEGREES = 0.2  # about 14 miles of latitude: a 3x3 block covers a 5 mile corridor


def cell_of(lat, lon):
    return (math.floor(lat / GRID_DEGREES), math.floor(lon / GRID_DEGREES))


def build_grid(stations):
    """Index stations by grid cell once at startup. stations need .lat and .lon."""
    grid = {}
    for idx, st in enumerate(stations):
        grid.setdefault(cell_of(st.lat, st.lon), []).append(idx)
    return grid


def stations_along_route(route_points, cumulative_miles, stations, grid, max_offset_miles=5.0):
    """Return {station_index: (miles_from_start, offset_miles)} for stations near the route.

    miles_from_start is the distance along the route to the closest route point.
    offset_miles is how far the station is from the route.
    """
    found = {}
    for (lat, lon), along in zip(route_points, cumulative_miles):
        ci, cj = cell_of(lat, lon)
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                for idx in grid.get((ci + di, cj + dj), ()):
                    st = stations[idx]
                    d = haversine_miles(lat, lon, st.lat, st.lon)
                    if d <= max_offset_miles:
                        best = found.get(idx)
                        if best is None or d < best[1]:
                            found[idx] = (along, d)
    return found
