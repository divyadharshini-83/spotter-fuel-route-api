import unittest
from dataclasses import dataclass
from unittest.mock import patch

from routeplanner.services.corridor import build_grid
from routeplanner.services.routing import RouteResult
from routeplanner.services.trip import plan_trip


@dataclass
class FakeStation:
    name: str
    address: str
    city: str
    state: str
    price: float
    lat: float
    lon: float


CFG = {"provider": "osrm", "ors_key": "", "allow_online": False, "user_agent": "test",
       "range_miles": 500, "mpg": 10, "start_fuel_miles": 500, "corridor_miles": 5}


class FakeData:
    def __init__(self, stations):
        self.stations = stations
        self.grid = build_grid(stations)
        self.city_index = {("startville", "XX"): (40.0, -100.0)}


class TripTests(unittest.TestCase):
    def test_full_pipeline_with_one_routing_call(self):
        # a straight west-to-east route, about 1,000 miles long along latitude 40
        route_pts = [(40.0, -100.0), (40.0, -85.0)]
        route = RouteResult(route_pts, distance_miles=1000.0, duration_hours=16.0)
        stations = [FakeStation("Cheap", "I-1", "A", "XX", 3.0, 40.01, -94.0),
                    FakeStation("Dear", "I-1", "B", "XX", 4.5, 40.01, -90.0),
                    FakeStation("Far away", "I-2", "C", "XX", 1.0, 43.0, -94.0)]
        with patch("routeplanner.services.trip.fetch_route", return_value=route) as mocked:
            result = plan_trip("40.0,-100.0", "40.0,-85.0", FakeData(stations), CFG)
        self.assertEqual(mocked.call_count, 1)
        names = [s["name"] for s in result["fuel_stops"]]
        self.assertIn("Cheap", names)
        self.assertNotIn("Far away", names)
        self.assertGreater(result["total_fuel_cost"], 0)
        self.assertEqual(result["map_geojson"]["type"], "FeatureCollection")


if __name__ == "__main__":
    unittest.main()
