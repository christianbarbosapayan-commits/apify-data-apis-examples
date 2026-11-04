# Economic calendar API from official sources: alerts for high-impact releases (JavaScript)

*Disclosure: I build and maintain the Apify Actor used in this tutorial (`ocius-data/economic-calendar`). The alert logic works with any calendar that has stable event IDs; the code below uses ours.*

Traders, analysts and fintech apps all need the same thing every morning: which market-moving releases come out this week, at what time in their own time zone, and what the previous value was. Most economic calendars are copied from trading websites whose terms forbid redistribution, so they are risky to put inside a product.

This tutorial uses an Apify Actor that builds the calendar only from the official release calendars of statistics agencies and central banks (BLS, BEA, U.S. Census Bureau, Federal Reserve, Eurostat, ECB, ONS, Statistics Canada, Bank of Canada, ABS and RBA). Every row carries its source URL, its licence and the attribution text the agency asks for. We will build a Node.js script that:

1. fetches the high-importance releases of the next days,
2. prints them in your time zone, or posts them to Slack,
3. optionally alerts only events it has not alerted before.

## What you need

- Node.js 18 or later.
- A free Apify account and its API token (Console, Settings, API and Integrations).
- The official client: `npm install apify-client`.

## Step 1: the calendar for the next 7 days

```javascript
import { ApifyClient } from 'apify-client';

const client = new ApifyClient({ token: process.env.APIFY_TOKEN });

const run = await client.actor('ocius-data/economic-calendar').call({
    dateFrom: 'today',
    dateTo: '+7d',
    countries: ['US', 'EA'],
    importance: ['high'],
    timezone: 'America/New_York',
});

const { items } = await client.dataset(run.defaultDatasetId).listItems();
for (const e of items) console.log(e.datetimeUtc, e.country, e.event, e.referencePeriod, e.previous, e.unit);
```

The inputs that matter:

- `dateFrom` and `dateTo` accept dates (`2026-11-01`) or relative values (`today`, `tomorrow`, `-7d`, `+2w`). The maximum range is 366 days.
- `countries`: `US`, `EA` (euro area), `GB`, `CA`, `AU`. Empty means all five.
- `importance`: `high`, `medium`, `low`. High covers CPI and inflation flash estimates, the U.S. jobs report and other labour force surveys, GDP, retail sales, personal income and outlays, and central bank rate decisions.
- `releaseStatus`: `all`, `released` (time already passed) or `scheduled`.
- `timezone`: an IANA time zone used to read the date range.

## Step 2: the rows you get

This is the example row from the Actor's documentation, shortened:

```json
{
  "eventId": "6cbcbbf49b72d188",
  "datetimeUtc": "2026-10-14T12:30:00.000Z",
  "datetimeLocal": "2026-10-14T08:30:00-04:00",
  "timezone": "America/New_York",
  "timeType": "official",
  "dateStatus": "confirmed",
  "country": "US",
  "currency": "USD",
  "event": "Consumer Price Index",
  "referencePeriod": "September 2026",
  "category": "inflation",
  "importance": "high",
  "status": "released",
  "actual": 3.7,
  "forecast": null,
  "previous": 3.4,
  "unit": "%",
  "metric": "CPI-U all items, year over year",
  "source": "U.S. Bureau of Labor Statistics",
  "sourceUrl": "https://www.bls.gov/schedule/2026/home.htm",
  "license": "Public domain (U.S. government work)"
}
```

Details that matter for an alert:

- `datetimeUtc` is always present; `datetimeLocal` is the time in the agency's own time zone. Daylight saving time is handled per time zone.
- `eventId` is stable across runs, even when a release is rescheduled. Use it to deduplicate.
- `timeType: "standard"` means the agency publishes the date and the time is its standing practice (FOMC 14:00 ET, ECB 14:15 CET, Bank of Canada 9:45 ET). `dateStatus: "provisional"` means the agency marks the date as provisional.
- `actual` and `previous` come from the agencies' statistics APIs for the most traded indicators. Scheduled events have no `actual` yet.
- `forecast` is always null: no official source publishes a market consensus.

## Step 3: a morning alert

The full script is [`javascript/economic_calendar_alert.mjs`](../javascript/economic_calendar_alert.mjs) in the examples repository. It asks only for high-importance releases that are still scheduled, sorts them by time and formats each time in the zone you choose:

```bash
export APIFY_TOKEN=your_token
node javascript/economic_calendar_alert.mjs 7 America/New_York US,EA
node javascript/economic_calendar_alert.mjs 14 Europe/London "" --only-new
```

Each line has the time in your zone, the country and currency, the release and reference period, and the previous value when there is one. Releases with a standard time or a provisional date are marked, so nobody plans around a time the agency has not confirmed.

- Set `SLACK_WEBHOOK_URL` to post the alert to a Slack channel instead of printing it.
- With `--only-new`, the script keeps the `eventId` of every event it has alerted in `economic_calendar_seen.json` and alerts only new ones. Run it every morning and the channel shows only releases added or newly in range.

## Step 4: collect actual values at release time

For a dashboard that shows the actual figure next to the previous one, schedule a second task every 15 minutes during release hours with `"releaseStatus": "released"` and `"dateFrom": "today"`, `"dateTo": "today"`. The values come from the BLS, Eurostat, ONS and Statistics Canada APIs. Right at release time an agency's API can lag its press release by a few minutes; the next run fills `actual`. Deduplicate with `eventId`.

## Cost

The Actor charges one `calendar-event` event per row saved, with no start fee. Actual and previous values, sources that could not be read, events removed by your filters and the run summary are free. Rows measured by the developer in November 2026:

| Typical use | Rows |
|---|---|
| Next 7 days, all countries, high and medium importance (default input) | 16 |
| Next 7 days, all countries, all importance levels | 22 |
| One month, all countries, high and medium importance | 49 |
| 35 days, United States only, high importance | 7 |

Multiply the rows by the price of the `calendar-event` event on the Actor's pricing tab. A daily alert of high-importance events returns only a handful of rows per run.

## Reusing the data

Each row carries its `license` and `attribution`. Public domain, the Open Government Licence, CC BY 4.0 and the Statistics Canada Open Licence allow commercial reuse with attribution. The RBA asks that customers be told when its free data is part of a paid service. This is not legal advice; read the licence of each source before publishing.

## Limits worth knowing

- Five economies in this version: United States, euro area, United Kingdom, Canada and Australia. Bank of England dates are not included because the Bank's terms allow only personal and internal use.
- Values cover the main indicators only. U.S. GDP and PCE values are not included yet.
- ECB, ABS, RBA and Bank of Canada list only upcoming dates, so past ranges for those sources return fewer events.

**Try it:** [Economic Calendar API on Apify](https://apify.com/ocius-data/economic-calendar). The script used here is in the [examples repository](https://github.com/christianbarbosapayan-commits/apify-data-apis-examples). Feature requests are welcome in the Actor's Issues tab.
