"""Minimal Django settings for the fuel route API."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def load_env_file(path):
    """Tiny .env reader so we do not need an extra dependency."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


load_env_file(BASE_DIR / ".env")

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-only-not-for-production")
DEBUG = os.environ.get("DJANGO_DEBUG", "False") == "True"
ALLOWED_HOSTS = [h for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",") if h]

INSTALLED_APPS = ["routeplanner"]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": ["django.template.context_processors.request"]},
    }
]

# The API does not store anything, but Django expects a DATABASES setting.
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}

CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
USE_TZ = True

# ---- Fuel route planner settings -------------------------------------------------
STATIONS_CSV = Path(os.environ.get("STATIONS_CSV", BASE_DIR / "data" / "stations_geocoded.csv"))
MAX_RANGE_MILES = 500          # vehicle range on a full tank
MILES_PER_GALLON = 10          # fuel economy
START_FUEL_MILES = 500         # assumption: the trip starts with a full tank (not billed)
CORRIDOR_MILES = 5             # a station counts as "on the route" within this distance
ROUTING_PROVIDER = os.environ.get("ROUTING_PROVIDER", "osrm")
ORS_API_KEY = os.environ.get("ORS_API_KEY", "")
GEOCODER_USER_AGENT = os.environ.get("GEOCODER_USER_AGENT", "spotter-route-assessment")
ALLOW_ONLINE_GEOCODING = os.environ.get("ALLOW_ONLINE_GEOCODING", "True") == "True"
ROUTE_CACHE_SECONDS = 24 * 60 * 60
