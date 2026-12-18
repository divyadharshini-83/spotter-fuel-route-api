"""One-time data preparation for the fuel price CSV.

Steps
  1. keep only stations in the contiguous USA (the CSV also has Canadian provinces, Alaska, Hawaii)
  2. remove duplicates: same OPIS id + address + city + state -> keep the LOWEST price
  3. geocode each distinct city (about 3,800) once with Nominatim and cache the answers
  4. write data/stations_geocoded.csv (commit this file so the API never geocodes at request time)

Run:
  python scripts/prepare_stations.py --clean-only                      # steps 1 and 2 only, instant
  python scripts/prepare_stations.py --user-agent "spotter-assessment you@example.com"
The geocoding step takes roughly an hour because Nominatim allows 1 request per second.
It saves progress in data/geocode_cache.json, so you can stop and run it again.
"""
import argparse
import csv
import json
import time
from pathlib import Path

import requests

STATE_NAMES = {
    "AL": "Alabama", "AZ": "Arizona", "AR": "Arkansas", "CA": "California", "CO": "Colorado",
    "CT": "Connecticut", "DE": "Delaware", "DC": "District of Columbia", "FL": "Florida", "GA": "Georgia",
    "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas", "KY": "Kentucky",
    "LA": "Louisiana", "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan",
    "MN": "Minnesota", "MS": "Mississippi", "MO": "Missouri", "MT": "Montana", "NE": "Nebraska",
    "NV": "Nevada", "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York",
    "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon",
    "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota",
    "TN": "Tennessee", "TX": "Texas", "UT": "Utah", "VT": "Vermont", "VA": "Virginia",
    "WA": "Washington", "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming",
}


def clean(input_path):
    kept = {}
    total = skipped_state = 0
    with open(input_path, newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            total += 1
            state = row["State"].strip().upper()
            if state not in STATE_NAMES:
                skipped_state += 1
                continue
            key = (row["OPIS Truckstop ID"].strip(), row["Address"].strip(), row["City"].strip(), state)
            price = float(row["Retail Price"])
            current = kept.get(key)
            if current is None or price < current["price"]:
                kept[key] = {"id": key[0], "name": row["Truckstop Name"].strip(), "address": key[1],
                             "city": key[2], "state": state, "price": price}
    print(f"rows read: {total}, dropped (not contiguous USA): {skipped_state}, unique stations kept: {len(kept)}")
    return list(kept.values())


def geocode_city(city, state, user_agent, session=None):
    client = session or requests
    resp = client.get(
        "https://nominatim.openstreetmap.org/search",
        params={"city": city, "state": STATE_NAMES[state], "country": "United States", "format": "json", "limit": 1},
        headers={"User-Agent": user_agent},
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()
    if not data:
        return None
    lat, lon = float(data[0]["lat"]), float(data[0]["lon"])
    if not (24 <= lat <= 50 and -125 <= lon <= -66):
        return None
    return [lat, lon]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/fuel-prices-for-be-assessment.csv")
    parser.add_argument("--out", default="data/stations_geocoded.csv")
    parser.add_argument("--cache", default="data/geocode_cache.json")
    parser.add_argument("--user-agent", default="")
    parser.add_argument("--limit", type=int, default=0, help="geocode only N new cities (for testing)")
    parser.add_argument("--clean-only", action="store_true")
    args = parser.parse_args()

    stations = clean(args.input)
    cities = sorted({(s["city"], s["state"]) for s in stations})
    print(f"distinct cities to geocode: {len(cities)}")
    if args.clean_only:
        return
    if not args.user_agent:
        raise SystemExit("Pass --user-agent 'app-name your-email' (Nominatim requires it).")

    cache_path = Path(args.cache)
    cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
    todo = [c for c in cities if f"{c[0]}|{c[1]}" not in cache]
    if args.limit:
        todo = todo[: args.limit]
    print(f"already cached: {len(cities) - len([c for c in cities if f'{c[0]}|{c[1]}' not in cache])}, to do now: {len(todo)}")

    with requests.Session() as session:
        for i, (city, state) in enumerate(todo, start=1):
            print(f"  [{i}/{len(todo)}] {city}, {state}", flush=True)
            try:
                cache[f"{city}|{state}"] = geocode_city(city, state, args.user_agent, session=session)
            except requests.RequestException as exc:
                print(f"  network problem on {city}, {state}: {exc} (will retry next run)", flush=True)
            time.sleep(1.1)  # Nominatim usage policy: at most 1 request per second
            if i % 10 == 0:
                cache_path.write_text(json.dumps(cache))
    cache_path.write_text(json.dumps(cache))

    written = 0
    missing = set()
    with open(args.out, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["id", "name", "address", "city", "state", "price", "lat", "lon"])
        for s in stations:
            coords = cache.get(f"{s['city']}|{s['state']}")
            if not coords:
                missing.add((s["city"], s["state"]))
                continue
            writer.writerow([s["id"], s["name"], s["address"], s["city"], s["state"], round(s["price"], 4), coords[0], coords[1]])
            written += 1
    Path("data/geocode_failures.txt").write_text("\n".join(f"{c}, {s}" for c, s in sorted(missing)))
    print(f"stations written: {written}; cities without coordinates: {len(missing)} (see data/geocode_failures.txt)")


if __name__ == "__main__":
    main()
