"""Cheapest fuel stations around a point, with an optional price trend.

Uses official open data: every station in Spain (MITECO) and France
(prix-carburants.gouv.fr). The script runs a radius search for one fuel, lists
the cheapest stations of the latest snapshot and saves every price to CSV. With
--trend-days it also asks for daily or weekly snapshots and prints the lowest
and median price of the area for each date.

Usage:
    export APIFY_TOKEN=your_token
    python python/cheapest_fuel_nearby.py 41.3874 2.1686                      # central Barcelona, diesel, 5 km
    python python/cheapest_fuel_nearby.py 40.4168 -3.7038 --fuel gasoline95 --radius 3 --top 5
    python python/cheapest_fuel_nearby.py 44.8378 -0.5792 --country FR --fuel diesel --trend-days 28 --weekly

The data is licensed for reuse with attribution: the script prints the
attribution text of each source, which you must show when you publish the
prices. Each price saved is one billable event (one fuel at one station on one
date). Check the Actor page for current pricing.
"""

import argparse
import csv
import os
import sys
from decimal import Decimal
from statistics import median

from apify_client import ApifyClient

ACTOR = "ocius-data/fuel-prices-official"
FUELS = ["diesel", "diesel_premium", "gasoline95", "gasoline95_premium", "gasoline95_e10", "gasoline98",
         "gasoline98_e10", "e85", "lpg", "cng", "lng", "hydrogen", "adblue"]
COLUMNS = ["priceDate", "stationId", "stationName", "address", "city", "postalCode", "region", "fuelType",
           "price", "currency", "unit", "distanceKm", "saleType", "priceUpdatedAt", "latitude", "longitude"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("latitude", type=float)
    parser.add_argument("longitude", type=float)
    parser.add_argument("--country", default="ES", choices=["ES", "FR"], help="Country with station-level data")
    parser.add_argument("--fuel", default="diesel", choices=FUELS)
    parser.add_argument("--radius", type=float, default=5, help="Radius in km")
    parser.add_argument("--top", type=int, default=10, help="Cheapest stations to print")
    parser.add_argument("--trend-days", type=int, default=0, help="Also fetch this many days of history (0 = current prices only)")
    parser.add_argument("--weekly", action="store_true", help="One snapshot per week instead of per day")
    parser.add_argument("--include-restricted", action="store_true", help="Keep Spanish stations restricted to fleets or members")
    parser.add_argument("--max-records", type=int, default=5000, help="The run stops after this many prices")
    parser.add_argument("--out", default="fuel_prices.csv")
    parser.add_argument("--max-cost", default="0.50", help="Maximum cost of the run in USD")
    args = parser.parse_args()

    client = ApifyClient(os.environ["APIFY_TOKEN"])
    run_input = {
        "countries": [args.country],
        "fuelTypes": [args.fuel],
        "latitude": args.latitude,
        "longitude": args.longitude,
        "radiusKm": args.radius,
        "historyDays": args.trend_days,
        "historyInterval": "weekly" if args.weekly else "daily",
        "maxRecords": args.max_records,
    }
    run = client.actor(ACTOR).call(run_input=run_input, max_total_charge_usd=Decimal(args.max_cost))
    if run is None or run.status != "SUCCEEDED":
        sys.exit(f"Run finished with status {run.status if run else 'unknown'}: https://console.apify.com/view/runs/{run.id if run else ''}")

    rows = list(client.dataset(run.default_dataset_id).iterate_items())
    if not args.include_restricted:
        rows = [r for r in rows if r.get("saleType") != "restricted"]
    if not rows:
        sys.exit("No prices matched. Widen the radius or check the RUN_SUMMARY record in Apify Console.")

    with open(args.out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(sorted(rows, key=lambda r: (r["priceDate"], r["price"])))

    latest_date = max(r["priceDate"] for r in rows)
    latest = sorted((r for r in rows if r["priceDate"] == latest_date), key=lambda r: (r["price"], r.get("distanceKm") or 0))
    unit = f"{latest[0]['currency']}/{latest[0]['unit']}"
    print(f"{len(latest)} stations with {args.fuel} within {args.radius} km on {latest_date}, cheapest first ({unit}):")
    for r in latest[:args.top]:
        # France does not publish station names, so the address identifies the station.
        name = r.get("stationName") or r.get("address") or r["stationId"]
        print(f"  {r['price']:.3f}  {r.get('distanceKm') or 0:>5.2f} km  {name}, {r.get('city') or ''}")
    prices = [r["price"] for r in latest]
    print(f"  Spread in the area: {max(prices) - min(prices):.3f} {unit} (median {median(prices):.3f})")

    if args.trend_days:
        print("Trend of the area (lowest and median price per date):")
        for day in sorted({r["priceDate"] for r in rows}):
            day_prices = [r["price"] for r in rows if r["priceDate"] == day]
            print(f"  {day}  lowest {min(day_prices):.3f}  median {median(day_prices):.3f}  ({len(day_prices)} stations)")

    print(f"All prices saved to {args.out}")
    for text in sorted({r["attribution"] for r in rows}):
        print(text)


if __name__ == "__main__":
    main()
