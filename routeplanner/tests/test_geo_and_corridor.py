import unittest
from dataclasses import dataclass

from routeplanner.services.corridor import build_grid, stations_along_route
from routeplanner.services.geo import densify, haversine_miles


@dataclass
class FakeStation:
    lat: float
    lon: float


class GeoTests(unittest.TestCase):
    def test_haversine_chicago_to_new_york(self):
        miles = haversine_miles(41.8781, -87.6298, 40.7128, -74.0060)
        self.assertTrue(705 < miles < 720, miles)

    def test_densify_limits_step_and_keeps_total(self):
        pts = [(40.0, -100.0), (40.0, -98.0)]
        dense, cum = densify(pts, max_step_miles=1.0)
        steps = [b - a for a, b in zip(cum, cum[1:])]
        self.assertTrue(max(steps) <= 1.0 + 1e-6)
        self.assertAlmostEqual(cum[-1], haversine_miles(40.0, -100.0, 40.0, -98.0), delta=0.5)


class CorridorTests(unittest.TestCase):
    def test_finds_near_and_skips_far_stations(self):
        route = [(40.0, -100.0), (40.0, -95.0)]
        dense, cum = densify(route, 1.0)
        near = FakeStation(40.02, -97.5)    # about 1.4 miles north of the route
        far = FakeStation(40.5, -97.5)      # about 35 miles away
        stations = [near, far]
        found = stations_along_route(dense, cum, stations, build_grid(stations), max_offset_miles=5.0)
        self.assertIn(0, found)
        self.assertNotIn(1, found)
        along, offset = found[0]
        self.assertTrue(offset < 5)
        self.assertAlmostEqual(along, haversine_miles(40.0, -100.0, 40.0, -97.5), delta=2.0)


if __name__ == "__main__":
    unittest.main()
