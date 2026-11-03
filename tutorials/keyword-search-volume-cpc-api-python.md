# Google Ads search volume and CPC for a keyword list, without a Google Ads account (Python)

*Disclosure: I build and maintain the Apify Actor used in this tutorial (`ocius-data/keyword-metrics`). The data comes from the DataForSEO Keywords Data API, which you can also use directly with your own DataForSEO account.*

Search volume and cost per click (CPC) are the two numbers most keyword decisions start from: which pages to write, which products to advertise, which markets to enter. The source for both is the Google Ads Keyword Planner, and getting them out of it at scale is harder than it should be:

- The Keyword Planner requires a Google Ads account, and accounts without active campaigns see broad ranges ("1K-10K") instead of exact averages.
- The Google Ads API requires a developer token with an approval process, plus OAuth setup.
- Copying from the web interface works for ten keywords, not for a list of a thousand.

This tutorial takes a keyword list (from the command line or a text file) and writes a CSV with the average monthly searches, CPC, paid competition, top-of-page bids and a 12-month trend for each keyword, in any country, region or city.

## What you need

- Python 3.11 or later.
- A paid Apify plan and its API token (Console, Settings, API and Integrations). Every request to the data source has a real cost, so this Actor does not run on the free plan: the run stops at once and nothing is charged.
- The official client, version 3.x: `pip install "apify-client>=3"`.

## Step 1: metrics for a list of keywords

```python
import os
from decimal import Decimal
from apify_client import ApifyClient

client = ApifyClient(os.environ["APIFY_TOKEN"])

run = client.actor("ocius-data/keyword-metrics").call(
    run_input={
        "keywords": ["heat pump", "mini split", "heat pump installation"],
        "location": "United States",
        "language": "English",
        "includeMonthlySearches": True,
    },
    max_total_charge_usd=Decimal("1.00"),
)

for r in client.dataset(run.default_dataset_id).iterate_items():
    print(r["keyword"], r["searchVolume"], r.get("cpc"), r.get("competition"))
```

`max_total_charge_usd` caps what one run can cost. Before each batch, the Actor checks how many keywords the remaining limit can pay for, and reports the rest as `NOT_PROCESSED_CHARGE_LIMIT` in the run summary instead of failing.

Each row includes:

- `searchVolume`: average monthly searches over the last 12 months.
- `cpc`: average cost per click in USD. Null when advertisers did not bid on the keyword.
- `competition` (`LOW`, `MEDIUM`, `HIGH`) and `competitionIndex` (0-100): competition among advertisers, not organic difficulty.
- `lowTopOfPageBid` and `highTopOfPageBid`: the bid range to appear at the top of the page.
- `monthlySearches`: one entry per month, oldest first.
- `trend3MonthsPercent` and `trendYearOverYearPercent`: change between the last month and three or twelve months earlier.

`location` accepts a country, region or city by name ("Colombia", "London,England,United Kingdom") or a DataForSEO location code; `language` accepts a name or a code (`es`).

## Step 2: from a file to a CSV

The full script is [`python/keyword_volume_cpc.py`](../python/keyword_volume_cpc.py) in the examples repository. It reads keywords from the arguments or from a file, sorts the results by volume and writes a CSV with one column for the last 12 months:

```bash
export APIFY_TOKEN=your_token
python python/keyword_volume_cpc.py "heat pump"
python python/keyword_volume_cpc.py --file keywords.txt --location "United Kingdom" --out uk_keywords.csv
```

The output of a test run on 3 November 2026 with a single keyword:

```
1 of 1 keywords with data, 0 related keywords. United States, English.
keyword                                     volume     cpc competition    3m %
heat pump                                    74000    6.71        HIGH     +22
```

The CSV row for the same keyword:

```
type,keyword,searchVolume,cpc,competition,competitionIndex,lowTopOfPageBid,highTopOfPageBid,trend3MonthsPercent,trendYearOverYearPercent,last12Months
keyword,heat pump,74000,6.71,HIGH,100,1.77,9.79,22.3,,74000 74000 90500 110000 74000 60500 60500 60500 60500 74000 74000 74000
```

`trendYearOverYearPercent` is empty because it needs 13 months of data and the default range is 12. Set `dateFrom` in the input (up to 4 years back for Google) to get it. The monthly series also shows why one average is not enough for a seasonal keyword: in this test, monthly searches for "heat pump" ranged from 60,500 to 110,000.

## Step 3: related keyword ideas

Add `--suggestions 100` (input `includeSuggestions: true`, `maxSuggestions: 100`) to get related keywords from Google Ads with the same metrics, sorted by volume. They are generated from the first 20 keywords of your list and come back with `type: "suggestion"` and the seeds used in `seedKeywords`.

## Send a whole list in one run

The pricing has a fixed part per batch of up to 1,000 keywords and a small part per keyword with data. At the time of writing: USD 0.20 per batch plus USD 0.00025 per keyword with data (USD 0.25 per 1,000). Related keywords cost USD 0.00025 each plus one more USD 0.20 batch for the request that generates them, so `--suggestions 100` adds about USD 0.23. One keyword costs about USD 0.20; 500 keywords in one run cost about USD 0.33. Running 500 single-keyword runs would cost far more, so collect your keywords first and send them together. Keywords without data, invalid keywords and errors are not charged per keyword. Check the Actor page for current pricing.

## Limits worth knowing

- Google Ads does not report the current month; the trend ends with the last complete month.
- Google Ads rounds volumes into buckets (74,000, 90,500, 110,000 and so on) and groups close variants, such as singular and plural, under the same volume. This is how the Keyword Planner works.
- Low-volume keywords may return no data.
- Bing Ads data (`searchEngine: "bing"`) supports English, French and German only.

**Try it:** [Bulk Keyword Search Volume and CPC on Apify](https://apify.com/ocius-data/keyword-metrics). The script used here is in the [examples repository](https://github.com/christianbarbosapayan-commits/apify-data-apis-examples). Feature requests are welcome in the Actor's Issues tab.
