import unittest

from routeplanner.services.planner import Candidate, NoFeasibleRoute, plan_fuel_stops


class PlannerTests(unittest.TestCase):
    def test_short_trip_needs_no_stops(self):
        plan = plan_fuel_stops([Candidate(100, 3.5, "a")], total_miles=400)
        self.assertEqual(plan.stops, [])
        self.assertEqual(plan.total_cost, 0)

    def test_must_stop_when_trip_longer_than_range(self):
        # 900 mile trip, stations at mile 300 ($4) and 600 ($3).
        # Start full (500). Must stop at 300: buy 100 miles to reach 600 -> $40.
        # At 600 buy 300 miles to reach 900 -> $90. Total $130.
        plan = plan_fuel_stops([Candidate(300, 4.0, "A"), Candidate(600, 3.0, "B")], total_miles=900)
        self.assertAlmostEqual(plan.total_cost, 130.0, places=6)
        self.assertEqual([s.ref for s in plan.stops], ["A", "B"])
        self.assertEqual([s.miles_of_fuel for s in plan.stops], [100, 300])

    def test_prefers_cheaper_station_even_if_further(self):
        # 700 mile trip. Station at 100 costs $5, station at 200 costs $3.
        # Best is to buy 200 miles of fuel at mile 200 only: 20 gallons * $3 = $60.
        plan = plan_fuel_stops([Candidate(100, 5.0, "dear"), Candidate(200, 3.0, "cheap")], total_miles=700)
        self.assertAlmostEqual(plan.total_cost, 60.0, places=6)
        self.assertEqual([s.ref for s in plan.stops], ["cheap"])

    def test_total_gallons_matches_distance_when_tank_ends_empty(self):
        plan = plan_fuel_stops([Candidate(300, 4.0), Candidate(600, 3.0)], total_miles=900)
        # 900 miles driven, 500 came from the free starting tank, so 400 miles = 40 gallons were bought
        self.assertAlmostEqual(plan.total_gallons, 40.0, places=6)

    def test_gap_longer_than_range_raises(self):
        with self.assertRaises(NoFeasibleRoute):
            plan_fuel_stops([Candidate(100, 3.0)], total_miles=900)  # 100 -> 900 is 800 miles

    def test_stations_off_route_are_ignored(self):
        plan = plan_fuel_stops([Candidate(-5, 1.0), Candidate(5000, 1.0), Candidate(300, 4.0)], total_miles=700)
        self.assertEqual([s.ref for s in plan.stops], [None])


if __name__ == "__main__":
    unittest.main()
