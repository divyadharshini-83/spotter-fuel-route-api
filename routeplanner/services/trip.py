"""Glue: locations -> one routing call -> stations near the route -> cheapest fuel plan."""
import time

from .corridor import stations_along_route
from .geo import densify
from .locations import resolve_location
from .planner import Candidate, plan_fuel_stops
from .routing import fetch_route


def plan_trip(start_text, finish_text, data, cfg):
    """data: StationData. cfg: dict of settings. Returns a JSON-ready dict."""
    t0 = time.perf_counter()
    start = resolve_location(start_text, data.city_index, cfg["allow_online"], cfg["user_agent"])
    finish = resolve_location(finish_text, data.city_index, cfg["allow_online"], cfg["user_agent"])

    route = fetch_route((start.lat, start.lon), (finish.lat, finish.lon), cfg["provider"], cfg["ors_key"])
    dense, cumulative = densify(route.points, max_step_miles=1.0)
    total_miles = cumulative[-1]

    near = stations_along_route(dense, cumulative, data.stations, data.grid, cfg["corridor_miles"])
    candidates = [Candidate(along, data.stations[i].price, (data.stations[i], offset)) for i, (along, offset) in near.items()]
    plan = plan_fuel_stops(candidates, total_miles, cfg["range_miles"], cfg["mpg"], cfg["start_fuel_miles"])

    stops = []
    for order, s in enumerate(plan.stops, start=1):
        station, offset = s.ref
        stops.append({
            "order": order,
            "name": station.name,
            "address": station.address,
            "city": station.city,
            "state": station.state,
            "lat": station.lat,
            "lon": station.lon,
            "price_per_gallon": round(s.price, 3),
            "miles_from_start": round(s.miles_from_start, 1),
            "distance_off_route_miles": round(offset, 1),
            "gallons_to_buy": round(s.gallons, 2),
            "cost": round(s.cost, 2),
        })

    line = [[round(lon, 5), round(lat, 5)] for lat, lon in route.points]
    features = [{"type": "Feature", "properties": {"kind": "route"}, "geometry": {"type": "LineString", "coordinates": line}}]
    for label, loc in (("start", start), ("finish", finish)):
        features.append({"type": "Feature", "properties": {"kind": label, "label": loc.label},
                         "geometry": {"type": "Point", "coordinates": [loc.lon, loc.lat]}})
    for st in stops:
        features.append({"type": "Feature",
                         "properties": {"kind": "fuel_stop", "order": st["order"], "name": st["name"],
                                        "price_per_gallon": st["price_per_gallon"]},
                         "geometry": {"type": "Point", "coordinates": [st["lon"], st["lat"]]}})

    return {
        "start": {"lat": start.lat, "lon": start.lon, "label": start.label, "resolved_by": start.source},
        "finish": {"lat": finish.lat, "lon": finish.lon, "label": finish.label, "resolved_by": finish.source},
        "distance_miles": round(total_miles, 1),
        "driving_hours": round(route.duration_hours, 1),
        "fuel_stops": stops,
        "total_gallons_purchased": round(plan.total_gallons, 2),
        "total_fuel_cost": round(plan.total_cost, 2),
        "trip_gallons_at_mpg": round(total_miles / cfg["mpg"], 2),
        "map_geojson": {"type": "FeatureCollection", "features": features},
        "assumptions": {
            "vehicle_range_miles": cfg["range_miles"],
            "miles_per_gallon": cfg["mpg"],
            "starts_with_full_tank_not_billed": cfg["start_fuel_miles"] >= cfg["range_miles"],
            "station_must_be_within_miles_of_route": cfg["corridor_miles"],
            "prices": "Retail Price column of the supplied CSV; duplicates keep the lowest price",
        },
        "timing_ms": round((time.perf_counter() - t0) * 1000),
    }
