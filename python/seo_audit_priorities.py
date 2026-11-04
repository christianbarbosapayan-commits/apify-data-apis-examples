"""Technical SEO audit of a website, turned into a prioritized fix list.

The Actor crawls the site and returns one row per page, each with its issues
(code, severity, message, detail and fix), plus a free site summary row. This
script groups the issues by type and sorts them so the team fixes errors first
and, within each severity, the issues that affect the most pages. It also writes
the broken links with the pages that link to them.

Usage:
    export APIFY_TOKEN=your_token
    python python/seo_audit_priorities.py https://example.com
    python python/seo_audit_priorities.py https://example.com --max-pages 500 --external-links
    python python/seo_audit_priorities.py https://example.com --max-pages 30 --out issues.csv --broken-out broken.csv

Each page audited is one billable event; the site summary, link checks and
blocked or failed pages are free. --max-pages caps the pages and the cost, and
the run also gets a cost cap. Check the Actor page for current pricing.
"""

import argparse
import csv
import os
import sys
from collections import defaultdict
from decimal import Decimal

from apify_client import ApifyClient

ACTOR = "ocius-data/seo-site-audit"
PRICE_PER_PAGE = Decimal("0.003")  # page event, from the Actor's README (November 2026)
SEVERITY_ORDER = {"error": 0, "warning": 1, "notice": 2}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("url", help="Start URL, for example https://example.com")
    parser.add_argument("--max-pages", type=int, default=100, help="Maximum pages audited (and charged)")
    parser.add_argument("--max-depth", type=int, default=10, help="Clicks away from the start URL")
    parser.add_argument("--external-links", action="store_true", help="Also check links to other websites")
    parser.add_argument("--out", default="seo_issues.csv", help="CSV file with the prioritized issues")
    parser.add_argument("--broken-out", default="broken_links.csv", help="CSV file with the broken links")
    args = parser.parse_args()

    max_cost = args.max_pages * PRICE_PER_PAGE
    print(f"Auditing up to {args.max_pages} pages of {args.url} (at most USD {max_cost:.2f})")

    client = ApifyClient(os.environ["APIFY_TOKEN"])
    run_input = {
        "startUrls": [{"url": args.url}],
        "maxPages": args.max_pages,
        "maxDepth": args.max_depth,
        "checkExternalLinks": args.external_links,
    }
    run = client.actor(ACTOR).call(run_input=run_input, max_total_charge_usd=max_cost)
    if run is None or run.status != "SUCCEEDED":
        sys.exit(f"Run finished with status {run.status if run else 'unknown'}: https://console.apify.com/view/runs/{run.id if run else ''}")

    rows = list(client.dataset(run.default_dataset_id).iterate_items())
    pages = [r for r in rows if r.get("type") == "page"]
    summary = next((r for r in rows if r.get("type") == "siteSummary"), None)
    if not pages:
        sys.exit("No page was audited. Check the RUN_SUMMARY record of the run in Apify Console.")

    # One entry per issue type: severity, pages affected, the fix and a few examples.
    issues = {}
    for page in pages:
        for issue in page.get("issues") or []:
            entry = issues.setdefault(issue["code"], {
                "severity": issue["severity"], "code": issue["code"], "message": issue["message"],
                "fix": issue["fix"], "pages": [],
            })
            entry["pages"].append((page["url"], issue.get("detail") or ""))
    ranked = sorted(issues.values(), key=lambda e: (SEVERITY_ORDER.get(e["severity"], 3), -len(e["pages"])))

    with open(args.out, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["priority", "severity", "code", "pagesAffected", "message", "fix", "examples"])
        for i, e in enumerate(ranked, 1):
            examples = " | ".join(f"{url} ({detail})" if detail else url for url, detail in e["pages"][:5])
            writer.writerow([i, e["severity"], e["code"], len(e["pages"]), e["message"], e["fix"], examples])

    # Broken links, grouped by target URL, most linked first.
    broken = defaultdict(lambda: {"statusCode": None, "error": None, "linkType": None, "from": [], "anchors": set()})
    for page in pages:
        for link in page.get("brokenLinksOnPage") or []:
            b = broken[link["url"]]
            b.update(statusCode=link.get("statusCode"), error=link.get("error"), linkType=link.get("linkType"))
            b["from"].append(page["url"])
            if link.get("anchorText"):
                b["anchors"].add(link["anchorText"])
    with open(args.broken_out, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["brokenUrl", "statusCode", "error", "linkType", "linkedFromPages", "anchorTexts", "examplePages"])
        for url, b in sorted(broken.items(), key=lambda kv: -len(kv[1]["from"])):
            writer.writerow([url, b["statusCode"], b["error"], b["linkType"], len(b["from"]),
                             " | ".join(sorted(b["anchors"])), " | ".join(b["from"][:5])])

    if summary:
        print(f"{summary['pagesAudited']} pages audited, average score {summary['averageScore']}/100, "
              f"status codes {summary['statusCodes']}")
    print(f"{len(ranked)} issue types, {len(broken)} broken link targets. Fix in this order:")
    for i, e in enumerate(ranked[:15], 1):
        print(f"{i:>3}. [{e['severity']:<7}] {e['code']:<28} {len(e['pages']):>5} pages  {e['fix']}")
    worst = sorted(pages, key=lambda p: p["score"])[:5]
    print("Lowest scoring pages:")
    for p in worst:
        print(f"  {p['score']:>3}  {p['statusCode']}  {p['url']}")
    print(f"Issues saved to {args.out}, broken links to {args.broken_out}")


if __name__ == "__main__":
    main()
