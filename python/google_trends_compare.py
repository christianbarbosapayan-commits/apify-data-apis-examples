"""Compare any number of search terms on one Google Trends 0-100 scale.

Google Trends compares at most five terms per request, and each request has its
own scale. With "compare" turned on, the Actor adds an anchor term to every batch
of five and rescales all values into one field, valueComparable.

Usage:
    export APIFY_TOKEN=your_token
    python python/google_trends_compare.py coffee tea beer wine water juice soda kombucha
    python python/google_trends_compare.py coffee tea --geo GB --time-range "today 3-m" --plot trends.png

Each search term that returns data is one billable event. Check the Actor page
for current pricing before running large lists.
"""

import argparse
import os
import sys

from apify_client import ApifyClient

ACTOR = "ocius-data/google-trends-reliable"
DEFAULT_TERMS = ["coffee", "tea", "beer", "wine", "water", "juice", "soda", "kombucha"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("terms", nargs="*", default=DEFAULT_TERMS, help="Search terms to compare")
    parser.add_argument("--geo", default="US", help="Country or region code, for example US, CO or US-CA. Empty for worldwide.")
    parser.add_argument("--time-range", default="today 12-m", help='Google Trends time range, for example "today 12-m" or "today 5-y"')
    parser.add_argument("--anchor", default="", help="Anchor term used when comparing more than five terms. Defaults to the first term.")
    parser.add_argument("--plot", default="", help="Optional path of a PNG chart (requires matplotlib)")
    args = parser.parse_args()

    client = ApifyClient(os.environ["APIFY_TOKEN"])
    run_input = {
        "searchTerms": args.terms,
        "compare": True,
        "geo": args.geo,
        "timeRange": args.time_range,
        "includeInterestOverTime": True,
        "includeInterestByRegion": False,
        "includeRelatedQueries": False,
    }
    if args.anchor:
        run_input["anchorTerm"] = args.anchor

    run = client.actor(ACTOR).call(run_input=run_input)
    if run is None or run.status != "SUCCEEDED":
        sys.exit(f"Run finished with status {run.status if run else 'unknown'}: https://console.apify.com/view/runs/{run.id if run else ''}")

    rows = [
        r for r in client.dataset(run.default_dataset_id).iterate_items()
        if r.get("type") == "interestOverTime" and not r.get("isPartial")
    ]
    if not rows:
        sys.exit("No interest over time rows were returned. See the run summary in Apify Console.")

    # Average interest per term on the common scale.
    totals: dict[str, list[float]] = {}
    for r in rows:
        value = r.get("valueComparable", r.get("value"))
        if value is not None:
            totals.setdefault(r["searchTerm"], []).append(float(value))

    print(f"Average interest, {args.geo or 'worldwide'}, {args.time_range} (common 0-100 scale):")
    for term, values in sorted(totals.items(), key=lambda kv: -sum(kv[1]) / len(kv[1])):
        print(f"  {term:<20} {sum(values) / len(values):6.1f}")

    if args.plot:
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(11, 5))
        for term in totals:
            series = sorted((r["date"], r.get("valueComparable", r.get("value"))) for r in rows if r["searchTerm"] == term)
            ax.plot([d for d, _ in series], [v for _, v in series], label=term)
        ax.set_ylabel("Interest (common 0-100 scale)")
        ax.legend(loc="upper left", fontsize="small")
        ax.set_xticks(ax.get_xticks()[:: max(1, len(ax.get_xticks()) // 8)])
        fig.autofmt_xdate()
        fig.tight_layout()
        fig.savefig(args.plot, dpi=120)
        print(f"Chart saved to {args.plot}")


if __name__ == "__main__":
    main()
