"""Check domain authority and backlinks for a list of sites and keep the good prospects.

Useful for link building, guest posts, digital PR and partner lists: paste the
candidate sites, set a minimum domain rank and a maximum spam score, and get two
lists, qualified and rejected, plus a CSV with every metric. The data comes from
the DataForSEO Backlinks index, so the numbers will not match Ahrefs, Moz or
Semrush exactly; compare sites with each other using the same source.

Usage:
    export APIFY_TOKEN=your_token
    python python/link_prospect_filter.py example.com wikipedia.org https://www.some-blog.com/post
    python python/link_prospect_filter.py --file prospects.txt --min-rank 30 --max-spam 15
    python python/link_prospect_filter.py --file prospects.txt --no-new-lost

Pricing is a fee per bulk request (each covers up to 1,000 domains: 6 requests
with new and lost links, 4 with --no-new-lost) plus a small fee per domain with
backlink data. Checking 500 domains in one run costs much less than 500 runs of
one domain. Check the Actor page for current pricing.
"""

import argparse
import csv
import os
import sys
from decimal import Decimal

from apify_client import ApifyClient

ACTOR = "ocius-data/domain-authority"
COLUMNS = [
    "input", "target", "domainRank", "authorityTier", "spamScore", "backlinks", "referringDomains",
    "referringMainDomains", "linksPerReferringDomain", "netReferringDomains", "newReferringDomains",
    "lostReferringDomains", "hasBacklinkData",
]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("domains", nargs="*", help="Domains or URLs to check")
    parser.add_argument("--file", default="", help="Text file with one domain or URL per line")
    parser.add_argument("--min-rank", type=int, default=20, help="Minimum domain rank, 0-100")
    parser.add_argument("--max-spam", type=int, default=30, help="Maximum spam score, 0-100")
    parser.add_argument("--min-referring-domains", type=int, default=50)
    parser.add_argument("--no-new-lost", action="store_true", help="Skip new and lost links (2 fewer bulk requests)")
    parser.add_argument("--out", default="prospects.csv", help="CSV file to write")
    parser.add_argument("--max-cost", default="2.00", help="Maximum cost of the run in USD")
    args = parser.parse_args()

    domains = list(args.domains)
    if args.file:
        with open(args.file, encoding="utf-8") as f:
            domains += [line.strip() for line in f if line.strip()]
    if not domains:
        parser.error("Give at least one domain or --file")

    client = ApifyClient(os.environ["APIFY_TOKEN"])
    run_input = {
        "domains": domains,
        "rankScale": "one_hundred",
        "includeNewLost": not args.no_new_lost,
        "newLostDays": 30,
    }
    run = client.actor(ACTOR).call(run_input=run_input, max_total_charge_usd=Decimal(args.max_cost))
    if run is None or run.status != "SUCCEEDED":
        sys.exit(f"Run finished with status {run.status if run else 'unknown'}: https://console.apify.com/view/runs/{run.id if run else ''}")

    rows = [r for r in client.dataset(run.default_dataset_id).iterate_items() if r.get("type") == "domain"]
    if not rows:
        sys.exit("No domain returned data. Check the RUN_SUMMARY record of the run in Apify Console.")

    def qualifies(r: dict) -> bool:
        return (
            bool(r.get("hasBacklinkData"))
            and (r.get("domainRank") or 0) >= args.min_rank
            and (r.get("spamScore") or 0) <= args.max_spam
            and (r.get("referringDomains") or 0) >= args.min_referring_domains
        )

    rows.sort(key=lambda r: r.get("domainRank") or 0, reverse=True)
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS + ["qualified"], extrasaction="ignore")
        writer.writeheader()
        for r in rows:
            writer.writerow({**r, "qualified": qualifies(r)})

    for label, group in (("Qualified", [r for r in rows if qualifies(r)]), ("Rejected", [r for r in rows if not qualifies(r)])):
        print(f"{label} ({len(group)}):")
        for r in group:
            net = r.get("netReferringDomains")
            trend = f", net referring domains in 30 days {net:+d}" if net is not None else ""
            print(f"  {r['target']:<35} rank {r.get('domainRank')}, spam {r.get('spamScore')}, "
                  f"{r.get('referringDomains')} referring domains{trend}")
    print(f"Thresholds: rank >= {args.min_rank}, spam <= {args.max_spam}, "
          f"referring domains >= {args.min_referring_domains}. All rows saved to {args.out}")


if __name__ == "__main__":
    main()
