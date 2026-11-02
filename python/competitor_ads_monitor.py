"""Daily report of new, stopped and resumed Google Ads of your competitors.

Monitoring mode keeps a snapshot per domain in a named key-value store in your
Apify account. The first run saves the current ads as the baseline and returns
them as NEW. Later runs return only ads that are NEW, STOPPED or RESUMED.

Usage:
    export APIFY_TOKEN=your_token
    export SLACK_WEBHOOK_URL=https://hooks.slack.com/services/...   # optional
    python python/competitor_ads_monitor.py competitor-a.com competitor-b.com --region US

Schedule it once a day (cron, GitHub Actions or an Apify schedule). Without
SLACK_WEBHOOK_URL the report is printed to the console.
"""

import argparse
import json
import os
import sys
import urllib.request
from collections import Counter

from apify_client import ApifyClient

ACTOR = "ocius-data/google-ads-transparency-reliable"


def post_to_slack(webhook_url: str, text: str) -> None:
    request = urllib.request.Request(
        webhook_url,
        data=json.dumps({"text": text}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    urllib.request.urlopen(request, timeout=30).read()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("domains", nargs="+", help="Competitor domains or advertiser names, for example nike.com")
    parser.add_argument("--region", default="", help="Two-letter country code, for example US. Empty for all regions.")
    parser.add_argument("--max-ads", type=int, default=50, help="Most recent ads checked per domain on each run")
    parser.add_argument("--store", default="competitor-ads-monitor", help="Name of the key-value store that keeps the snapshot")
    parser.add_argument("--stopped-after-days", type=int, default=3, help="Days without being shown before an ad counts as stopped")
    args = parser.parse_args()

    client = ApifyClient(os.environ["APIFY_TOKEN"])
    run = client.actor(ACTOR).call(run_input={
        "searchQueries": args.domains,
        "region": args.region,
        "maxAdsPerAdvertiser": args.max_ads,
        "monitorChanges": True,
        "monitorStoreName": args.store,
        "stoppedAfterDays": args.stopped_after_days,
    })
    if run is None or run.status != "SUCCEEDED":
        sys.exit(f"Run finished with status {run.status if run else 'unknown'}: https://console.apify.com/view/runs/{run.id if run else ''}")

    rows = list(client.dataset(run.default_dataset_id).iterate_items())
    counts = Counter(r.get("changeType", "UNKNOWN") for r in rows)

    lines = [f"Competitor ads report: {', '.join(args.domains)}"]
    lines.append(", ".join(f"{change}: {n}" for change, n in sorted(counts.items())) or "No changes since the last run.")
    for r in rows[:20]:
        text = r.get("headline") or r.get("landingUrl") or r.get("previewUrl") or ""
        lines.append(f"- {r.get('changeType')} | {r.get('advertiserName')} | {r.get('format')} | {text}")
    if len(rows) > 20:
        lines.append(f"... and {len(rows) - 20} more rows in dataset {run.default_dataset_id}")
    report = "\n".join(lines)

    webhook = os.environ.get("SLACK_WEBHOOK_URL")
    if webhook:
        post_to_slack(webhook, report)
        print("Report sent to Slack.")
    else:
        print(report)


if __name__ == "__main__":
    main()
