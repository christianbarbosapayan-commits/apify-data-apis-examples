# Technical SEO audit and broken link checker in Python: a prioritized fix list

*Disclosure: I build and maintain the Apify Actor used in this tutorial (`ocius-data/seo-site-audit`). The prioritization logic works with the export of any crawler that reports issues per page; the code below uses ours.*

A site audit is only useful if it tells the team what to fix first. Desktop crawlers produce long reports with dozens of tabs, and the work of turning them into a ranked to-do list is usually manual. This tutorial automates that step.

We use an Apify Actor that crawls a website with plain HTTP requests (no browser) and returns one row per page with its status code, redirects, title, meta description, H1, canonical, indexability, broken links and a list of issues, each with a severity and a fix. Then a short Python script:

1. groups the issues by type,
2. ranks them: errors first, then warnings, then notices, and within each severity the issues that affect the most pages,
3. writes the broken links with the pages that link to them.

## What you need

- Python 3.11 or later.
- A free Apify account and its API token (Console, Settings, API and Integrations).
- The official client, version 3.x: `pip install "apify-client>=3"`.

## Step 1: audit a site

```python
import os
from apify_client import ApifyClient

client = ApifyClient(os.environ["APIFY_TOKEN"])

run = client.actor("ocius-data/seo-site-audit").call(run_input={
    "startUrls": [{"url": "https://example.com"}],
    "maxPages": 100,
})

rows = list(client.dataset(run.default_dataset_id).iterate_items())
pages = [r for r in rows if r["type"] == "page"]
summary = next(r for r in rows if r["type"] == "siteSummary")
print(summary["pagesAudited"], summary["averageScore"])
```

The crawl starts at your URL, follows internal links breadth first, respects `robots.txt` and reads the XML sitemap to find orphan pages and sitemap errors. `maxPages` caps the pages audited and therefore the cost.

This is the example page row from the Actor's documentation, shortened:

```json
{
  "type": "page",
  "url": "https://example.com/pricing",
  "statusCode": 200,
  "indexable": true,
  "score": 79,
  "title": "Pricing · Example",
  "titleLength": 17,
  "h1Count": 1,
  "canonicalStatus": "self",
  "wordCount": 912,
  "responseTimeMs": 240,
  "brokenLinksOnPage": [
    { "url": "https://example.com/old-plan", "statusCode": 404, "error": null, "anchorText": "Legacy plan", "linkType": "internal" }
  ],
  "issues": [
    { "code": "BROKEN_LINKS", "severity": "error", "message": "The page links to URLs that return an error or do not respond.", "detail": "1 broken link", "fix": "Fix or remove the links listed in brokenLinksOnPage." },
    { "code": "TITLE_TOO_SHORT", "severity": "notice", "message": "The title is shorter than 30 characters.", "detail": "17 characters", "fix": "Use a more descriptive title of 30 to 60 characters." }
  ]
}
```

The `score` is 100 minus 15 per error type, 5 per warning type and 1 per notice type. Redirects are not followed blindly: a 301 shows `statusCode: 301`, with the full `redirectChain` and `finalStatusCode`.

## Step 2: rank the issues

The full script is [`python/seo_audit_priorities.py`](../python/seo_audit_priorities.py) in the examples repository. The core groups every issue by its `code` and sorts the groups:

```python
SEVERITY_ORDER = {"error": 0, "warning": 1, "notice": 2}

issues = {}
for page in pages:
    for issue in page.get("issues") or []:
        entry = issues.setdefault(issue["code"], {
            "severity": issue["severity"], "code": issue["code"],
            "message": issue["message"], "fix": issue["fix"], "pages": [],
        })
        entry["pages"].append((page["url"], issue.get("detail") or ""))

ranked = sorted(issues.values(), key=lambda e: (SEVERITY_ORDER[e["severity"]], -len(e["pages"])))
```

Run it from the command line:

```bash
export APIFY_TOKEN=your_token
python python/seo_audit_priorities.py https://example.com --max-pages 200
```

It writes two files:

- `seo_issues.csv`: one row per issue type with `priority`, `severity`, `code`, `pagesAffected`, `message`, `fix` and up to five example URLs with their detail. This is the to-do list to share with developers and content writers.
- `broken_links.csv`: one row per broken target URL with its status code or error, whether it is internal or external, how many pages link to it, the anchor texts and example pages. Fixing the most linked broken URL first removes the most broken links per change.

It also prints the pages audited, the average score, the count per status code from the free site summary and the five lowest-scoring pages.

## Step 3: what the issue codes mean

Errors are the issues that cost rankings or crawl budget directly: `PAGE_4XX`, `PAGE_5XX`, `REDIRECT_LOOP`, `REDIRECT_TO_ERROR`, `BROKEN_LINKS`, `MISSING_TITLE`, `CANONICAL_BROKEN`, `NOINDEX_IN_SITEMAP` and `SITEMAP_URL_NOT_200`. Warnings include `REDIRECT_CHAIN`, `DUPLICATE_TITLE`, `MISSING_META_DESCRIPTION`, `MISSING_H1`, `NOINDEX`, `ORPHAN_PAGE` and `SLOW_RESPONSE` (HTML slower than 1.5 seconds). Notices are improvements such as `TITLE_TOO_SHORT`, `MISSING_CANONICAL`, `NOT_IN_SITEMAP` and `IMAGES_WITHOUT_ALT`. The full glossary, with the fix for each code, is on the Actor page.

## Step 4: monitor it every week

Two common setups:

- **Broken link monitor:** schedule the audit weekly in Apify Console and alert when `brokenLinksCount > 0` on any page.
- **Site migration check:** after a migration, audit the old URLs and confirm that every one redirects in one hop to a page that returns 200 (no `REDIRECT_CHAIN`, no `REDIRECT_TO_ERROR`).

Add `--external-links` to also check links to other websites. Link checks are not charged.

## Cost

At the time of writing: USD 0.003 per page audited, with no start fee. The site summary, the sitemap URL list, link checks and blocked, failed or non-HTML URLs are free. Examples from the Actor's documentation:

| Scenario | Pages | Cost |
|---|---|---|
| Quick check of a small site | 30 | USD 0.09 |
| Typical small business site | 200 | USD 0.60 |
| Weekly broken link monitor, 500 pages, for a month | 2,000 | USD 6.00 |
| Large site audit | 10,000 | USD 30.00 |

The script passes `max_pages × 0.003` as the cost cap of the run. Check the Actor page for current pricing.

## Limits worth knowing

- Pages are read as HTML without running JavaScript. Sites that build their content only in the browser show little text and few links; server-rendered and static sites are fully covered.
- `responseTimeMs` is the HTML download time from the Apify data centre, not Core Web Vitals.
- Links that answer 401, 403, 429 or 999 (logins, LinkedIn, rate limits) are treated as access-restricted, not broken.

**Try it:** [Website SEO Audit and Broken Link Checker on Apify](https://apify.com/ocius-data/seo-site-audit). The script used here is in the [examples repository](https://github.com/christianbarbosapayan-commits/apify-data-apis-examples). Feature requests are welcome in the Actor's Issues tab.
