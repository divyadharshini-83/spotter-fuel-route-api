import hashlib
import json

from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .services.locations import LocationError
from .services.planner import NoFeasibleRoute
from .services.routing import RoutingError
from .services.stations import get_station_data
from .services.trip import plan_trip


def _config():
    return {
        "provider": settings.ROUTING_PROVIDER,
        "ors_key": settings.ORS_API_KEY,
        "allow_online": settings.ALLOW_ONLINE_GEOCODING,
        "user_agent": settings.GEOCODER_USER_AGENT,
        "range_miles": settings.MAX_RANGE_MILES,
        "mpg": settings.MILES_PER_GALLON,
        "start_fuel_miles": settings.START_FUEL_MILES,
        "corridor_miles": settings.CORRIDOR_MILES,
    }


def _read_inputs(request):
    if request.method == "POST":
        try:
            body = json.loads(request.body or b"{}")
        except json.JSONDecodeError:
            raise LocationError("Body must be valid JSON like {\"start\": \"Chicago, IL\", \"finish\": \"Denver, CO\"}.")
        return body.get("start"), body.get("finish")
    return request.GET.get("start"), request.GET.get("finish")


@csrf_exempt  # stateless JSON API: no cookies or sessions are used
@require_http_methods(["GET", "POST"])
def route_api(request):
    """GET /api/route/?start=Chicago, IL&finish=Denver, CO   or   POST the same as JSON."""
    try:
        start, finish = _read_inputs(request)
        if not start or not finish:
            raise LocationError("Both 'start' and 'finish' are required.")

        key = "route:" + hashlib.sha256(f"{start.strip().lower()}|{finish.strip().lower()}".encode()).hexdigest()
        result = cache.get(key)
        cached = result is not None
        if result is None:
            result = plan_trip(start, finish, get_station_data(), _config())
            cache.set(key, result, settings.ROUTE_CACHE_SECONDS)
        return JsonResponse({**result, "served_from_cache": cached})
    except LocationError as exc:
        return JsonResponse({"error": str(exc)}, status=400)
    except NoFeasibleRoute as exc:
        return JsonResponse({"error": str(exc)}, status=422)
    except RoutingError as exc:
        return JsonResponse({"error": str(exc)}, status=502)


def map_page(request):
    """A tiny Leaflet page that calls the API and draws the route (handy for the demo)."""
    return render(request, "routeplanner/map.html")
