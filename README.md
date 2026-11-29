# Data APIs for Google Trends, Jobs, Ads, App Stores, News, Flights, Hotels, SEO, Local SEO, Economic Calendar and Fuel Prices: Python and JavaScript examples

Ready-to-run examples for the [ocius-data](https://apify.com/ocius-data) Actors on Apify. Every Actor works as a REST API: send a JSON input and get JSON, CSV or Excel back. You do not need to run a browser or manage proxies, and you are charged per result with data plus a small start fee per run.

| API | What you get | Status |
|---|---|---|
| [Google Trends API](https://apify.com/ocius-data/google-trends-reliable) | Interest over time and by region, related queries, Trending Now, and more than 5 terms on one scale | ![status](https://apify.com/actor-badge?actor=ocius-data/google-trends-reliable) |
| [Google Ads Transparency Center API](https://apify.com/ocius-data/google-ads-transparency-reliable) | Competitor ads by domain with creatives, landing pages and dates; monitor for new and stopped ads | ![status](https://apify.com/actor-badge?actor=ocius-data/google-ads-transparency-reliable) |
| [ATS Jobs API](https://apify.com/ocius-data/ats-jobs-scraper) | Greenhouse, Lever, Ashby and Workday jobs in one schema; new and closed jobs | ![status](https://apify.com/actor-badge?actor=ocius-data/ats-jobs-scraper) |
| [Google Jobs API](https://apify.com/ocius-data/google-jobs-reliable) | Jobs from Google Jobs with salaries and apply links; mode for new jobs only | ![status](https://apify.com/actor-badge?actor=ocius-data/google-jobs-reliable) |
| [App Store and Google Play API](https://apify.com/ocius-data/app-store-data-reliable) | App details, keyword ranks and top charts for App Store Optimization (ASO) | ![status](https://apify.com/actor-badge?actor=ocius-data/app-store-data-reliable) |
| [Google News API](https://apify.com/ocius-data/google-news-reliable) | Articles by keyword, topic, location or top headlines, with the publisher's real URL | ![status](https://apify.com/actor-badge?actor=ocius-data/google-news-reliable) |
| [Google Flights API](https://apify.com/ocius-data/google-flights-prices) | Itineraries with airlines, times, stops and prices; cheapest price per date in a range | ![status](https://apify.com/actor-badge?actor=ocius-data/google-flights-prices) |
| [Google Hotels Prices API](https://apify.com/ocius-data/google-hotels-reliable) | Hotel prices by date with ratings and amenities, and the price on each booking site | ![status](https://apify.com/actor-badge?actor=ocius-data/google-hotels-reliable) |
| [Keyword Search Volume and CPC API](https://apify.com/ocius-data/keyword-metrics) | Google Ads search volume, cost per click, competition and monthly trend, without a Google Ads account | ![status](https://apify.com/actor-badge?actor=ocius-data/keyword-metrics) |
| [Domain Authority and Backlinks API](https://apify.com/ocius-data/domain-authority) | Domain rank, backlinks, referring domains, spam score and new and lost links for domain lists | ![status](https://apify.com/actor-badge?actor=ocius-data/domain-authority) |
| [Google Autocomplete Keyword Ideas API](https://apify.com/ocius-data/google-autocomplete-keyword-ideas) | Long-tail keyword ideas and questions from Google Search, YouTube and Google Shopping autocomplete, in any country | ![status](https://apify.com/actor-badge?actor=ocius-data/google-autocomplete-keyword-ideas) |
| [Google Maps Rank Grid Tracker](https://apify.com/ocius-data/google-maps-rank-grid) | Rank of a business at every point of a geo-grid, top 3 competitors per point, share of local voice and a heatmap | ![status](https://apify.com/actor-badge?actor=ocius-data/google-maps-rank-grid) |
| [Website SEO Audit and Broken Link Checker](https://apify.com/ocius-data/seo-site-audit) | Site-wide crawl with broken links, redirects, titles, meta descriptions, canonicals, sitemap coverage and a score per page | ![status](https://apify.com/actor-badge?actor=ocius-data/seo-site-audit) |
| [Economic Calendar API](https://apify.com/ocius-data/economic-calendar) | Release calendar of the US, euro area, UK, Canada and Australia from official sources, with actual and previous values | ![status](https://apify.com/actor-badge?actor=ocius-data/economic-calendar) |
| [Fuel Prices API](https://apify.com/ocius-data/fuel-prices-official) | Official station prices for Spain and France with radius search, and weekly national averages for the EU | ![status](https://apify.com/actor-badge?actor=ocius-data/fuel-prices-official) |

## Setup

1. Create a free Apify account and copy your API token from **Console > Settings > API and Integrations**.
2. Export it: `export APIFY_TOKEN=your_token` (Windows PowerShell: `$env:APIFY_TOKEN="your_token"`).
3. Install a client:
   - Python 3.11 or later: `pip install -r requirements.txt` (installs `apify-client` 3.x).
   - Node.js 18 or later: `npm install` (installs `apify-client` for JavaScript).

## One request with curl

Every Actor supports a synchronous endpoint that runs it and returns the dataset in the same call (for runs of up to 5 minutes):

```bash
curl -X POST "https://api.apify.com/v2/acts/ocius-data~google-trends-reliable/run-sync-get-dataset-items?format=json" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"searchTerms": ["air conditioner", "heat pump"], "geo": "US", "timeRange": "today 12-m"}'
```

## Python

```python
import os
from apify_client import ApifyClient

client = ApifyClient(os.environ["APIFY_TOKEN"])

def run(actor, payload):
    result = client.actor(actor).call(run_input=payload)
    return list(client.dataset(result.default_dataset_id).iterate_items())

# Google Trends: 8 terms on one 0-100 scale (field valueComparable)
trends = run("ocius-data/google-trends-reliable", {
    "searchTerms": ["coffee", "tea", "beer", "wine", "water", "juice", "soda", "kombucha"],
    "compare": True, "geo": "US",
    "includeInterestByRegion": False, "includeRelatedQueries": False,
})

# Competitor ads pointing to a domain
ads = run("ocius-data/google-ads-transparency-reliable", {
    "searchQueries": ["nike.com"], "region": "US", "maxAdsPerAdvertiser": 50,
})

# Jobs from Greenhouse, Lever and Ashby in one schema
jobs = run("ocius-data/ats-jobs-scraper", {
    "companies": ["https://boards.greenhouse.io/stripe", "lever:spotify", "ashby:ramp"],
    "keywords": ["engineer"],
})
```

These examples use `apify-client` 3.x for Python, where `call()` returns a `Run` object (`run.default_dataset_id`). Version 2.x returned a dictionary (`run["defaultDatasetId"]`).

## JavaScript

```javascript
import { ApifyClient } from 'apify-client';

const client = new ApifyClient({ token: process.env.APIFY_TOKEN });

// Top free finance apps in Google Play, United States
const { defaultDatasetId } = await client.actor('ocius-data/app-store-data-reliable').call({
    mode: 'topCharts',
    stores: ['googlePlay'],
    countries: ['us'],
    chartType: 'free',
    category: 'FINANCE',
    maxResults: 10,
});
const { items } = await client.dataset(defaultDatasetId).listItems();
console.log(items.map((i) => `${i.chartPosition}. ${i.title}`));
```

## Use the APIs from an AI agent (MCP)

The Actors run with limited permissions and take flat, list-based inputs, so they work through the Apify MCP server. Add the server to Claude, Cursor or any MCP client and include the Actors you need:

```
https://mcp.apify.com/?actors=ocius-data/google-trends-reliable,ocius-data/google-ads-transparency-reliable,ocius-data/ats-jobs-scraper
```

## Schedules, webhooks and no-code tools

- **Schedules:** save an input as a task in Apify Console and run it hourly, daily or weekly. With the monitoring options (only new jobs, new and stopped ads), scheduled runs are charged only for what changed.
- **Webhooks:** receive a POST request when a run finishes, then fetch the dataset.
- **Zapier, Make, n8n and Google Sheets:** use the official Apify integrations, or start from the ready-to-import templates in [`integrations/`](integrations/): seven n8n workflows, an Apps Script menu for Google Sheets, Make and Zapier guides and a webhook receiver.

## Examples in this repository

| File | Actor | Example |
|---|---|---|
| `python/google_trends_compare.py` | Google Trends API | Compare any number of terms on one scale, with an optional chart |
| `python/competitor_ads_monitor.py` | Google Ads Transparency Center API | Daily report of new, stopped and resumed competitor ads, printed or sent to Slack |
| `python/job_feed_new_and_closed.py` | ATS Jobs API | Local job feed that adds new jobs and removes closed ones |
| `python/app_store_keyword_ranks.py` | App Store and Google Play API | Keyword ranks in both stores for ASO |
| `javascript/trending_now_feed.mjs` | Google Trends API | Trending Now feed for one country |
| `javascript/google_jobs_new_only.mjs` | Google Jobs API | Job alert that returns only jobs not seen in earlier runs |
| `python/flight_price_tracker.py` | Google Flights API | Daily price check of one route with a CSV price history |
| `javascript/hotel_rates_by_site.mjs` | Google Hotels Prices API | Hotels of a destination, cheapest first, with the price on each booking site |
| `javascript/google_news_monitor.mjs` | Google News API | News monitor that prints only articles not seen in earlier runs |
| `python/keyword_volume_cpc.py` | Keyword Search Volume and CPC API | Search volume, CPC and trend for a keyword list, saved to CSV |
| `python/link_prospect_filter.py` | Domain Authority and Backlinks API | Qualified and rejected link prospects by rank, spam score and referring domains |
| `python/autocomplete_keyword_ideas.py` | Google Autocomplete Keyword Ideas API | Long-tail keyword ideas and questions for a list of seeds, saved to CSV |
| `javascript/maps_rank_grid_heatmap.mjs` | Google Maps Rank Grid Tracker | Local rank grid of a business, saved as heatmap-ready CSV files, with the most frequent competitors |
| `python/seo_audit_priorities.py` | Website SEO Audit and Broken Link Checker | Site audit turned into a prioritized fix list and a broken link report |
| `javascript/economic_calendar_alert.mjs` | Economic Calendar API | Alert of the upcoming high-impact releases in your time zone, printed or sent to Slack |
| `python/cheapest_fuel_nearby.py` | Fuel Prices API | Cheapest stations around a point, with an optional price trend for the area |

Each script prints its usage with `--help` (Python) or in the header comment (JavaScript). Start with small limits: every Actor is charged per result, and the scripts accept options such as `--max-results`, `--max-ads`, `--max-jobs`, `--max-pages` and `--max-records`. The keyword and domain scripts also set a maximum cost per run (`--max-cost`), because their pricing includes a fixed fee per batch: send one list per run instead of one keyword or domain per run. These two Actors buy their data from DataForSEO on every request, so they run on paid Apify plans only.

## Integration templates

Import a workflow and connect an Actor to Slack, email or Google Sheets in a few minutes. See [`integrations/README.md`](integrations/README.md).

## Tutorials

- [Google Trends API in Python without pytrends 429 errors](tutorials/google-trends-api-python.md)
- [Monitor competitors' Google Ads with the Ads Transparency Center](tutorials/google-ads-transparency-api.md)
- [One API for Greenhouse, Lever, Ashby and Workday jobs](tutorials/ats-jobs-api-greenhouse-lever-workday.md)
- [Track flight prices daily with a scheduled API call](tutorials/google-flights-price-tracker.md)
- [Compare hotel rates across Booking.com, Expedia and the official site](tutorials/google-hotels-rates-by-booking-site.md)
- [A Google News monitor that returns real article URLs](tutorials/google-news-monitor-real-urls.md)
- [Google Ads search volume and CPC without a Google Ads account](tutorials/keyword-search-volume-cpc-api-python.md)
- [Filter link-building prospects by domain authority in bulk](tutorials/bulk-domain-authority-link-prospects.md)
- [Google Autocomplete API in Python: long-tail keyword ideas and questions to CSV](tutorials/google-autocomplete-keyword-ideas-python.md)
- [Google Maps rank grid tracker with an API: a local SEO heatmap in JavaScript](tutorials/google-maps-rank-grid-local-seo.md)
- [Technical SEO audit and broken link checker in Python: a prioritized fix list](tutorials/seo-site-audit-broken-links-python.md)
- [Economic calendar API from official sources: alerts for high-impact releases](tutorials/economic-calendar-api-high-impact-alerts.md)
- [Find the cheapest fuel near any location with official open data](tutorials/cheapest-fuel-prices-spain-france-api.md)

## Support

Open an issue on the Actor page in Apify Store, or in this repository. Feature requests are counted and prioritized.

*These examples are maintained by the developer of the ocius-data Actors. They are released under the MIT License.*
