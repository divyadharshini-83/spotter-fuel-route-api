# Fuel Route API (Django)

Given a start and finish inside the USA, the API returns the driving route (as GeoJSON for a map),
the cheapest places to fuel up along it, and the total fuel cost.
Vehicle: 500 mile range, 10 miles per gallon. Fuel prices come from `data/fuel-prices-for-be-assessment.csv`.

> **How this was built:** [FILL IN: be specific and honest, for example "I designed the approach and wrote the
> code; I used an AI assistant (Claude) for a starter project and reviews, and I can explain every file."]

## How it works

1. **Prepare data once** (`scripts/prepare_stations.py`): drop non-US rows, remove duplicate stations (keep the
   lowest price), geocode each distinct city once, save `data/stations_geocoded.csv`.
   The CSV has no coordinates, so this is required. The API never geocodes stations at request time.
2. **Start up:** load the stations into memory with a grid index.
3. **Per request:** resolve start/finish (see below), make **one** routing API call, find stations within
   5 miles of the route, then choose the cheapest fuel stops with a small dynamic program.
4. **Cache:** the same start/finish pair is answered from memory the second time.

### Calls to the free map API
- `start` and `finish` can be `"lat,lon"` or `"City, ST"`. `"City, ST"` is resolved from our own station table,
  so there is **no extra call**. Any other text (an address) uses one optional Nominatim lookup per place.
- Routing: **one** call to OSRM (public demo server, no key) or OpenRouteService (free key).

### Fuel stop algorithm (dynamic programming)
State = (station, fuel on arrival in whole miles). Moves: buy one more mile of fuel at the station
(cost = price / 10), or drive to the next station (uses the gap in miles). For every fuel level the
cheapest cost is kept, so the result is the **minimum total fuel cost** that never leaves the tank empty.
It is exact to 1 mile and takes about 25 ms for a 3,000 mile route with 2,500 candidate stations.

## Assumptions
- The trip starts with a **full 500 mile tank that is not billed**. Cost is only the fuel bought at stops.
- A station counts as "on the route" if it is within 5 miles of the route (`CORRIDOR_MILES`).
- Station positions are city-level (from city geocoding), so they are approximate.
- Duplicate rows for the same station keep the lowest price. Canadian rows are ignored.
- Only the contiguous USA is supported.
- If two stations on the route are more than 500 miles apart, the API answers HTTP 422.

## Setup
```
python -m venv venv
venv\Scripts\activate            # Windows (use: source venv/bin/activate on Mac/Linux)
pip install -r requirements.txt
copy .env.example .env           # then edit .env
python scripts/prepare_stations.py --user-agent "spotter-assessment your-email@example.com"
python manage.py runserver
```
Tip: while the geocoding runs (about an hour, it saves progress), you can try
`python scripts/prepare_stations.py --user-agent "..." --limit 300` first to get a partial file.

## Use it
Browser demo: http://127.0.0.1:8000/map/

API (works in Postman):
```
GET  http://127.0.0.1:8000/api/route/?start=Chicago, IL&finish=Denver, CO

POST http://127.0.0.1:8000/api/route/
{"start": "Chicago, IL", "finish": "Los Angeles, CA"}
```
Response fields: `distance_miles`, `fuel_stops` (name, address, price, miles_from_start, gallons_to_buy, cost),
`total_fuel_cost`, `total_gallons_purchased`, `map_geojson` (paste into https://geojson.io to see the map),
`assumptions`, `timing_ms`, `served_from_cache`.

## Tests
```
python manage.py test
```
The planner, geometry, corridor search and the full pipeline (routing call mocked) are covered.

## Project layout
```
config/                      Django settings and urls
routeplanner/views.py        the API endpoint and the map page
routeplanner/services/       geo, corridor search, planner (DP), routing client, locations, trip glue
routeplanner/tests/          unit tests
scripts/prepare_stations.py  one-time data preparation
data/                        input CSV and the geocoded output
```
