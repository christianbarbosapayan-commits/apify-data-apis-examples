"""Keyword ranks in the App Store and Google Play for App Store Optimization (ASO).

Runs a store search for each keyword and country and prints the apps in the
order the store returns them. Useful to track where your app and its
competitors rank for the keywords that matter to you.

Usage:
    export APIFY_TOKEN=your_token
    python python/app_store_keyword_ranks.py "budget tracker" "expense tracker" --country us --max-results 10

Each unique app saved is one billable event. Keep --max-results small while testing.
"""

import argparse
import os
import sys

from apify_client import ApifyClient

ACTOR = "ocius-data/app-store-data-reliable"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("keywords", nargs="+", help="Search terms, for example \"budget tracker\"")
    parser.add_argument("--store", action="append", choices=["appStore", "googlePlay"], help="Store to search (repeatable). Default: both.")
    parser.add_argument("--country", action="append", help="Two-letter country code (repeatable). Default: us.")
    parser.add_argument("--max-results", type=int, default=10, help="Maximum apps per keyword, store and country")
    args = parser.parse_args()

    client = ApifyClient(os.environ["APIFY_TOKEN"])
    run = client.actor(ACTOR).call(run_input={
        "mode": "search",
        "searchTerms": args.keywords,
        "stores": args.store or ["appStore", "googlePlay"],
        "countries": args.country or ["us"],
        "maxResults": args.max_results,
        "fetchFullDetails": False,
    })
    if run is None or run.status != "SUCCEEDED":
        sys.exit(f"Run finished with status {run.status if run else 'unknown'}: https://console.apify.com/view/runs/{run.id if run else ''}")

    rows = list(client.dataset(run.default_dataset_id).iterate_items())
    rows.sort(key=lambda r: (r.get("searchTerm") or "", r.get("store") or "", r.get("country") or "", r.get("searchPosition") or 0))
    for r in rows:
        print(f"{r.get('searchTerm')} | {r.get('store')} | {r.get('country')} | #{r.get('searchPosition')} {r.get('title')} ({r.get('appId')})")


if __name__ == "__main__":
    main()
