# Filter link-building prospects in bulk by domain authority, spam score and referring domains (Python)

*Disclosure: I build and maintain the Apify Actor used in this tutorial (`ocius-data/domain-authority`). The data comes from the DataForSEO Backlinks API, which you can also use directly with your own DataForSEO account.*

Link building, guest posting and digital PR start with a list of candidate sites, often hundreds of them, collected from search results, competitor backlinks or outreach tools. Before anyone writes an email, the list needs a first filter: is the site established, does it have real links pointing to it, and does it look like spam?

Checking that one domain at a time in an SEO tool is slow. This tutorial checks a whole list in one API call and splits it into qualified and rejected prospects with three thresholds you control: minimum domain rank, maximum spam score and minimum number of referring domains.

## A note on "domain authority"

There is no single domain authority. Moz (Domain Authority), Ahrefs (Domain Rating) and Semrush (Authority Score) each compute their own score from their own crawl of the web. The numbers in this tutorial come from the DataForSEO index: `domainRank` on a 0-100 scale, plus backlinks, referring domains and a spam score. They will not match the other tools exactly. Use them to compare sites with each other, from the same source, not to compare with a number you saw elsewhere.

## What you need

- Python 3.11 or later.
- A paid Apify plan and its API token (Console, Settings, API and Integrations). Every request to the data source has a real cost, so this Actor does not run on the free plan: the run stops at once and nothing is charged.
- The official client, version 3.x: `pip install "apify-client>=3"`.

## Step 1: metrics for a list of domains

```python
import os
from decimal import Decimal
from apify_client import ApifyClient

client = ApifyClient(os.environ["APIFY_TOKEN"])

run = client.actor("ocius-data/domain-authority").call(
    run_input={
        "domains": ["apify.com", "wikipedia.org", "https://www.example.com/some/page"],
        "rankScale": "one_hundred",
        "includeNewLost": True,
        "newLostDays": 30,
    },
    max_total_charge_usd=Decimal("2.00"),
)

for r in client.dataset(run.default_dataset_id).iterate_items():
    print(r["target"], r["domainRank"], r["spamScore"], r["referringDomains"], r.get("netReferringDomains"))
```

You can paste URLs: `https://`, `www.` and paths are removed, and each entry is checked as a whole domain, subdomains included. Each row includes:

- `domainRank`: the authority score, 0 to 100. 0 means no backlinks.
- `backlinks`, `referringDomains` and `referringMainDomains` (referring domains counted by root domain).
- `spamScore`: 0 to 100; higher means more spam signals.
- `linksPerReferringDomain`: backlinks divided by referring domains. Very high values usually mean sitewide links, such as footers or blogrolls.
- With `includeNewLost`: backlinks and referring domains gained and lost in the period, and `netReferringDomains` (gained minus lost). A positive value means the site is still earning links.
- `authorityTier`: `very_low` to `very_high`, handy as a filter column in a spreadsheet.

## Step 2: qualified and rejected

The full script is [`python/link_prospect_filter.py`](../python/link_prospect_filter.py) in the examples repository. The filter is one function:

```python
def qualifies(r: dict) -> bool:
    return (
        bool(r.get("hasBacklinkData"))
        and (r.get("domainRank") or 0) >= args.min_rank
        and (r.get("spamScore") or 0) <= args.max_spam
        and (r.get("referringDomains") or 0) >= args.min_referring_domains
    )
```

Run it with your list:

```bash
export APIFY_TOKEN=your_token
python python/link_prospect_filter.py --file prospects.txt --min-rank 30 --max-spam 15
```

The output for three well-known domains with the default thresholds (`python python/link_prospect_filter.py wikipedia.org example.com apify.com`), checked on 2 November 2026 with new and lost links:

```
Qualified (3):
  wikipedia.org                       rank 96, spam 18, 6238765 referring domains, net referring domains in 30 days +104683
  example.com                         rank 90, spam 19, 474576 referring domains, net referring domains in 30 days +55390
  apify.com                           rank 78, spam 17, 12995 referring domains, net referring domains in 30 days +2930
Rejected (0):
Thresholds: rank >= 20, spam <= 30, referring domains >= 50. All rows saved to prospects.csv
```

`example.com` is a useful warning. It is a domain reserved for documentation, so countless pages link to it, and it passes the default thresholds with a rank of 90. With `--max-spam 15`, all three would be rejected: spam scores between 17 and 19 are common even for large, legitimate sites, so set that threshold after looking at your own list. Metrics tell you a site is established; they do not tell you it is relevant or that it publishes anything. Use the filter to shorten the list, then review the qualified sites by hand.

The script also writes a CSV with every metric and a `qualified` column, sorted by rank, so you can adjust the thresholds in a spreadsheet without running the check again.

## Step 3: go deeper on the shortlist

For the few sites that pass, the Actor offers paid extras per domain:

- `includeProfile`: referring IPs and subnets, dofollow and nofollow backlinks, broken backlinks and the link breakdown by type, TLD and country. Many links from few IP addresses is a common sign of a private blog network.
- `topReferringDomains` and `topBacklinks`: the strongest referring domains and backlinks of each site, with anchor text and dofollow status. On a competitor's domain, this is a list of sites that already link to your topic.

Run these on the shortlist, not on the full list: they cost more per domain than the core metrics.

## Cost

Send the whole list in one run. At the time of writing, the price is USD 0.10 per bulk request (each covers up to 1,000 domains: 6 requests with new and lost links, 4 without) plus USD 0.002 per domain with backlink data. Ten domains with new and lost links cost about USD 0.62; 1,000 domains cost about USD 2.60. Use `--no-new-lost` to skip new and lost links and save 2 bulk requests per group. Domains without backlinks, invalid entries and errors are not charged per domain. Check the Actor page for current pricing.

## Limits worth knowing

- New and lost links are available for the last 365 days.
- A domain entry counts links to all its subdomains. To measure a single page, set `targetScope` to `url`.
- Dofollow backlinks are calculated as all backlinks minus nofollow ones, so links marked only as sponsored or ugc count as dofollow in that figure.

**Try it:** [Bulk Domain Authority and Backlinks Checker on Apify](https://apify.com/ocius-data/domain-authority). The script used here is in the [examples repository](https://github.com/christianbarbosapayan-commits/apify-data-apis-examples). Feature requests are welcome in the Actor's Issues tab.
