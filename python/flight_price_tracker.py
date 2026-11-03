"""Track the price of one flight route over time with Google Flights data.

Each run searches one route and set of dates, appends the cheapest price (and the
cheapest nonstop price, when there is one) to a CSV file, and prints the change
since the previous check of the same search. Run it once a day, for example
with cron, Windows Task Scheduler or a scheduled Apify task, to build a price
history.

Usage:
    export APIFY_TOKEN=your_token
    python python/flight_price_tracker.py BOG MIA 2026-12-15 --return-date 2026-12-22
    python python/flight_price_tracker.py "New York" London 2027-01-20 --currency GBP --max-stops nonstop
    python python/flight_price_tracker.py JFK LAX 2026-12-10 --max-results 10 --history prices.csv

The cheapest price is the lowest among the itineraries saved. Google lists its
"best" flights first, not the cheapest, so a higher --max-results covers more of
the results page. Each itinerary saved is one billable event, so --max-results
also caps the cost of each check. Check the Actor page for current pricing.
"""

import argparse
import csv
import os
import sys
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

from apify_client import ApifyClient

ACTOR = "ocius-data/google-flights-prices"
FIELDS = [
    "checkedAt", "origin", "destination", "departureDate", "returnDate", "currency",
    "itineraries", "cheapestPrice", "cheapestAirlines", "cheapestStops",
    "cheapestNonstopPrice", "googleFlightsUrl",
]


def last_price(history: Path, key: tuple) -> float | None:
    """Cheapest price of the most recent earlier check of the same search."""
    if not history.exists():
        return None
    previous = None
    with history.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if (row["origin"], row["destination"], row["departureDate"], row["returnDate"], row["currency"]) == key:
                previous = float(row["cheapestPrice"])
    return previous


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("origin", help="Airport code (BOG) or city (\"New York\")")
    parser.add_argument("destination", help="Airport code or city")
    parser.add_argument("departure_date", help="YYYY-MM-DD")
    parser.add_argument("--return-date", default="", help="YYYY-MM-DD. Leave empty for one-way prices.")
    parser.add_argument("--currency", default="USD", help="ISO currency code, for example USD, EUR or COP")
    parser.add_argument("--country", default="US", help="Market you search from, for example US, CO or ES")
    parser.add_argument("--adults", type=int, default=1)
    parser.add_argument("--max-stops", default="any", choices=["any", "nonstop", "one_or_fewer", "two_or_fewer"])
    parser.add_argument("--max-results", type=int, default=20, help="Itineraries saved (and charged) per check")
    parser.add_argument("--history", default="flight_prices.csv", help="CSV file that keeps the price history")
    args = parser.parse_args()

    client = ApifyClient(os.environ["APIFY_TOKEN"])
    run_input = {
        "origin": args.origin,
        "destination": args.destination,
        "departureDate": args.departure_date,
        "returnDate": args.return_date,
        "adults": args.adults,
        "maxStops": args.max_stops,
        "currency": args.currency,
        "country": args.country,
        "maxResults": args.max_results,
    }
    # The cost cap is a second safety net on top of --max-results.
    run = client.actor(ACTOR).call(run_input=run_input, max_total_charge_usd=Decimal("0.50"))
    if run is None or run.status != "SUCCEEDED":
        sys.exit(f"Run finished with status {run.status if run else 'unknown'}: https://console.apify.com/view/runs/{run.id if run else ''}")

    flights = [r for r in client.dataset(run.default_dataset_id).iterate_items() if r.get("price") is not None]
    if not flights:
        sys.exit("No priced flights were found for this search. See the run summary in Apify Console.")

    cheapest = min(flights, key=lambda r: r["price"])
    nonstop = [r["price"] for r in flights if r.get("stops") == 0]
    row = {
        "checkedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "origin": args.origin,
        "destination": args.destination,
        "departureDate": args.departure_date,
        "returnDate": args.return_date,
        "currency": cheapest["currency"],
        "itineraries": len(flights),
        "cheapestPrice": cheapest["price"],
        "cheapestAirlines": " + ".join(cheapest.get("airlines") or []),
        "cheapestStops": cheapest.get("stops"),
        "cheapestNonstopPrice": min(nonstop) if nonstop else "",
        "googleFlightsUrl": cheapest.get("googleFlightsUrl", ""),
    }

    history = Path(args.history)
    key = (row["origin"], row["destination"], row["departureDate"], row["returnDate"], row["currency"])
    previous = last_price(history, key)

    is_new_file = not history.exists()
    with history.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if is_new_file:
            writer.writeheader()
        writer.writerow(row)

    trip = f"{args.origin} -> {args.destination}, {args.departure_date}" + (f" to {args.return_date}" if args.return_date else " (one way)")
    print(f"{trip}: {len(flights)} itineraries")
    print(f"  Cheapest: {row['cheapestPrice']} {row['currency']} | {row['cheapestAirlines']} | {row['cheapestStops']} stop(s)")
    if nonstop:
        print(f"  Cheapest nonstop: {row['cheapestNonstopPrice']} {row['currency']}")
    if previous is None:
        print(f"  First check of this search. History saved to {history}")
    else:
        change = row["cheapestPrice"] - previous
        print(f"  Change since the previous check: {change:+.2f} {row['currency']} (was {previous})")


if __name__ == "__main__":
    main()
