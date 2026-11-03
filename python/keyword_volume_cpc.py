"""Search volume, CPC and competition for a keyword list, saved to CSV.

The data comes from Google Ads (the same data as the Keyword Planner) through the
DataForSEO API. You do not need a Google Ads account. Keywords are read from the
command line or from a text file with one keyword per line.

Usage:
    export APIFY_TOKEN=your_token
    python python/keyword_volume_cpc.py "heat pump" "mini split" "heat pump installation"
    python python/keyword_volume_cpc.py --file keywords.txt --location "United Kingdom" --out uk_keywords.csv
    python python/keyword_volume_cpc.py "aire acondicionado" --location Colombia --language es --suggestions 50

Pricing is a fee per batch of up to 1,000 keywords plus a small fee per keyword
with data, so one list of 500 keywords costs much less than 500 runs of one
keyword. Keywords without data are not charged per keyword. Check the Actor page
for current pricing before running large lists.
"""

import argparse
import csv
import os
import sys
from decimal import Decimal

from apify_client import ApifyClient

ACTOR = "ocius-data/keyword-metrics"
COLUMNS = [
    "type", "keyword", "searchVolume", "cpc", "competition", "competitionIndex",
    "lowTopOfPageBid", "highTopOfPageBid", "trend3MonthsPercent", "trendYearOverYearPercent",
]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("keywords", nargs="*", help="Keywords to measure")
    parser.add_argument("--file", default="", help="Text file with one keyword per line")
    parser.add_argument("--location", default="United States", help='Country, region or city, for example "United States" or "Colombia"')
    parser.add_argument("--language", default="English", help="Language name or code, for example English or es")
    parser.add_argument("--suggestions", type=int, default=0, help="Also return up to N related keywords (0 = off)")
    parser.add_argument("--out", default="keywords.csv", help="CSV file to write")
    parser.add_argument("--max-cost", default="1.00", help="Maximum cost of the run in USD")
    args = parser.parse_args()

    keywords = list(args.keywords)
    if args.file:
        with open(args.file, encoding="utf-8") as f:
            keywords += [line.strip() for line in f if line.strip()]
    if not keywords:
        parser.error("Give at least one keyword or --file")

    client = ApifyClient(os.environ["APIFY_TOKEN"])
    run_input = {
        "keywords": keywords,
        "location": args.location,
        "language": args.language,
        "includeMonthlySearches": True,
        "includeSuggestions": args.suggestions > 0,
    }
    if args.suggestions > 0:
        run_input["maxSuggestions"] = args.suggestions

    run = client.actor(ACTOR).call(run_input=run_input, max_total_charge_usd=Decimal(args.max_cost))
    if run is None or run.status != "SUCCEEDED":
        sys.exit(f"Run finished with status {run.status if run else 'unknown'}: https://console.apify.com/view/runs/{run.id if run else ''}")

    rows = list(client.dataset(run.default_dataset_id).iterate_items())
    if not rows:
        sys.exit("No keyword returned data. Check the RUN_SUMMARY record of the run in Apify Console.")
    rows.sort(key=lambda r: r.get("searchVolume") or 0, reverse=True)

    with open(args.out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS + ["last12Months"], extrasaction="ignore")
        writer.writeheader()
        for r in rows:
            months = r.get("monthlySearches") or []
            writer.writerow({**r, "last12Months": " ".join(str(m["searchVolume"]) for m in months[-12:])})

    measured = sum(1 for r in rows if r.get("type") == "keyword")
    print(f"{measured} of {len(set(k.lower() for k in keywords))} keywords with data, "
          f"{len(rows) - measured} related keywords. {args.location}, {args.language}.")
    print(f"{'keyword':<40} {'volume':>9} {'cpc':>7} {'competition':>11} {'3m %':>7}")
    for r in rows[:20]:
        cpc = f"{r['cpc']:.2f}" if r.get("cpc") is not None else "-"
        # Change between the last month and three months earlier. The year-over-year
        # change (trendYearOverYearPercent) needs 13 months: set dateFrom to get it.
        trend = f"{r['trend3MonthsPercent']:+.0f}" if r.get("trend3MonthsPercent") is not None else "-"
        print(f"{r['keyword'][:40]:<40} {r['searchVolume']:>9} {cpc:>7} {r.get('competition') or '-':>11} {trend:>7}")
    print(f"All rows saved to {args.out}")


if __name__ == "__main__":
    main()
