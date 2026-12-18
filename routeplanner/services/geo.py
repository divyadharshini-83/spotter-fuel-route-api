"""Small geometry helpers (pure Python, no Django)."""
import math

EARTH_RADIUS_MILES = 3958.7613


def haversine_miles(lat1, lon1, lat2, lon2):
    """Great-circle distance between two points in miles."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = p2 - p1
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * EARTH_RADIUS_MILES * math.asin(math.sqrt(a))


def densify(points, max_step_miles=1.0):
    """Insert points so no two neighbours are more than max_step_miles apart.

    points: list of (lat, lon). Returns (dense_points, cumulative_miles) where
    cumulative_miles[i] is the distance along the route to dense_points[i].
    """
    if not points:
        return [], []
    dense = [points[0]]
    cumulative = [0.0]
    for (lat1, lon1), (lat2, lon2) in zip(points, points[1:]):
        seg = haversine_miles(lat1, lon1, lat2, lon2)
        steps = max(1, math.ceil(seg / max_step_miles))
        prev = dense[-1]
        for i in range(1, steps + 1):
            t = i / steps
            pt = (lat1 + (lat2 - lat1) * t, lon1 + (lon2 - lon1) * t)
            cumulative.append(cumulative[-1] + haversine_miles(prev[0], prev[1], pt[0], pt[1]))
            dense.append(pt)
            prev = pt
    return dense, cumulative
