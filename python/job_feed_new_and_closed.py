"""Job board feed that adds new jobs and removes closed ones.

Reads Greenhouse, Lever, Ashby and Workday boards in one normalized schema.
With onlyNewSinceLastRun and reportClosedJobs, each run returns only jobs not
delivered before and jobs that closed since the previous runs. This script keeps
a local JSON feed (keyed by jobKey) in sync with those changes.

Usage:
    export APIFY_TOKEN=your_token
    python python/job_feed_new_and_closed.py https://boards.greenhouse.io/stripe lever:spotify ashby:ramp --keyword engineer

Schedule it every few hours. Closed jobs are reported after a job is missing
from two complete listings in a row, so they appear from the third run onward.
"""

import argparse
import json
import os
import sys
from pathlib import Path

from apify_client import ApifyClient

ACTOR = "ocius-data/ats-jobs-scraper"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("companies", nargs="+", help="Board URLs, ats:name forms (greenhouse:stripe) or bare board names")
    parser.add_argument("--keyword", action="append", default=[], help="Keep jobs whose title contains this word (repeatable)")
    parser.add_argument("--max-jobs", type=int, default=0, help="Maximum jobs saved per run across all companies (0 = no limit)")
    parser.add_argument("--store", default="job-feed-monitor", help="Name of the key-value store that remembers delivered jobs")
    parser.add_argument("--feed", default="jobs_feed.json", help="Local JSON file that holds the open jobs")
    args = parser.parse_args()

    client = ApifyClient(os.environ["APIFY_TOKEN"])
    run_input = {
        "companies": args.companies,
        "keywords": args.keyword,
        "onlyNewSinceLastRun": True,
        "reportClosedJobs": True,
        "monitoringStoreName": args.store,
        "descriptionFormat": "none",
    }
    if args.max_jobs:
        run_input["maxTotalJobs"] = args.max_jobs

    run = client.actor(ACTOR).call(run_input=run_input)
    if run is None or run.status != "SUCCEEDED":
        sys.exit(f"Run finished with status {run.status if run else 'unknown'}: https://console.apify.com/view/runs/{run.id if run else ''}")

    feed_path = Path(args.feed)
    feed = json.loads(feed_path.read_text(encoding="utf-8")) if feed_path.exists() else {}

    added = removed = 0
    for row in client.dataset(run.default_dataset_id).iterate_items():
        key = row["jobKey"]
        if row.get("recordType") == "closed":
            if feed.pop(key, None) is not None:
                removed += 1
        else:
            feed[key] = {
                "company": row.get("company"),
                "title": row.get("title"),
                "location": row.get("location"),
                "isRemote": row.get("isRemote"),
                "salaryMin": row.get("salaryMin"),
                "salaryMax": row.get("salaryMax"),
                "salaryCurrency": row.get("salaryCurrency"),
                "applyUrl": row.get("applyUrl") or row.get("jobUrl"),
                "postedAt": row.get("postedAt"),
            }
            added += 1

    feed_path.write_text(json.dumps(feed, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Added {added} new jobs, removed {removed} closed jobs. Open jobs in {feed_path}: {len(feed)}")
    for key, job in list(feed.items())[:10]:
        print(f"  {job['company']} | {job['title']} | {job['location']}")


if __name__ == "__main__":
    main()
