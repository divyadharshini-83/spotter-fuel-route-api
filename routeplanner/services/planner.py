"""Choose the cheapest fuel stops along a route.

Idea (dynamic programming, 1 mile resolution):
  state  = (station k, fuel on arrival in whole miles of range, 0..range)
  moves  = buy 1 more mile of fuel at station k (cost = price / mpg dollars per mile)
           drive to the next station k+1 (uses fuel equal to the gap, rounded up)
The start has a full tank for free (assumption) and the destination is the last node.
For every arrival fuel level we keep the cheapest cost, so the result is the minimum
total fuel cost that still never runs the tank empty. numpy keeps it fast.
"""
import math
from dataclasses import dataclass, field

import numpy as np

INF = float("inf")


class NoFeasibleRoute(Exception):
    """Raised when two neighbouring stations are further apart than the vehicle range."""

    def __init__(self, gap_start_miles, gap_end_miles, range_miles):
        self.gap_start_miles = gap_start_miles
        self.gap_end_miles = gap_end_miles
        self.range_miles = range_miles
        super().__init__(
            f"No fuel station within {range_miles} miles between mile {gap_start_miles:.0f} "
            f"and mile {gap_end_miles:.0f} of the route."
        )


@dataclass
class Candidate:
    miles_from_start: float
    price: float            # dollars per gallon
    ref: object = None      # anything the caller wants back (for example the station)


@dataclass
class PlanStop:
    ref: object
    miles_from_start: float
    price: float
    miles_of_fuel: int
    gallons: float
    cost: float


@dataclass
class Plan:
    stops: list = field(default_factory=list)
    total_cost: float = 0.0
    total_gallons: float = 0.0


def _dedupe(candidates, total_miles):
    """Keep the cheapest candidate per whole mile and drop those off the route."""
    best = {}
    for c in candidates:
        if c.miles_from_start < 0 or c.miles_from_start > total_miles:
            continue
        key = int(c.miles_from_start)
        if key not in best or c.price < best[key].price:
            best[key] = c
    return [best[k] for k in sorted(best)]


def plan_fuel_stops(candidates, total_miles, range_miles=500, mpg=10.0, start_fuel_miles=None):
    """Return the cheapest Plan. Raises NoFeasibleRoute if the trip cannot be driven."""
    if start_fuel_miles is None:
        start_fuel_miles = range_miles
    start_fuel_miles = min(int(start_fuel_miles), range_miles)

    if total_miles <= start_fuel_miles:
        return Plan()  # the starting tank is enough

    stations = _dedupe(candidates, total_miles)
    # nodes: start (no price), stations..., destination (no price)
    positions = [0.0] + [c.miles_from_start for c in stations] + [float(total_miles)]
    prices = [None] + [c.price for c in stations] + [None]
    n = len(positions)

    gaps = [int(math.ceil(positions[k + 1] - positions[k])) for k in range(n - 1)]
    # first gap is covered by the starting tank
    for k, gap in enumerate(gaps):
        if gap > range_miles:
            raise NoFeasibleRoute(positions[k], positions[k + 1], range_miles)

    size = range_miles + 1
    arrive = np.full((n, size), INF)      # cheapest cost to ARRIVE at node k with f miles of fuel
    after = np.full((n, size), INF)       # cheapest cost to LEAVE node k with f miles of fuel
    source = np.zeros((n, size), dtype=np.int32)  # fuel level we had on arrival (before buying)
    idx = np.arange(size)

    arrive[0, start_fuel_miles] = 0.0

    for k in range(n):
        price = prices[k]
        if price is None:
            after[k] = arrive[k]
            source[k] = idx
        else:
            c = price / mpg  # dollars per mile of fuel
            x = arrive[k] - c * idx
            run_min = np.minimum.accumulate(x)
            after[k] = run_min + c * idx
            # last index where the running minimum was achieved
            hit = np.where(x == run_min, idx, -1)
            source[k] = np.maximum.accumulate(hit)
        if k < n - 1:
            gap = gaps[k]
            arrive[k + 1, : size - gap] = after[k, gap:]

    end_fuel = int(np.argmin(arrive[n - 1]))
    if not np.isfinite(arrive[n - 1, end_fuel]):
        raise NoFeasibleRoute(0.0, float(total_miles), range_miles)

    # walk backwards to see how much fuel was bought at each station
    bought = {}
    arrive_fuel = end_fuel  # fuel on arrival at the destination
    for k in range(n - 2, -1, -1):
        depart_fuel = arrive_fuel + gaps[k]          # fuel when leaving node k
        arrival_here = int(source[k, depart_fuel])   # fuel when arriving at node k
        if prices[k] is not None and depart_fuel > arrival_here:
            bought[k] = depart_fuel - arrival_here
        arrive_fuel = arrival_here

    plan = Plan()
    for k in sorted(bought):
        c = stations[k - 1]
        miles = bought[k]
        gallons = miles / mpg
        cost = gallons * c.price
        plan.stops.append(PlanStop(c.ref, c.miles_from_start, c.price, miles, gallons, cost))
        plan.total_cost += cost
        plan.total_gallons += gallons
    return plan
