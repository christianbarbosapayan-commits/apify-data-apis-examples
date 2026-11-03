# Build a Google News monitor that returns real article URLs, not news.google.com redirects (Node.js)

*Disclosure: I build and maintain the Apify Actor used in this tutorial (`ocius-data/google-news-reliable`). The Google News RSS feeds described below are public, and you can read them directly if you prefer.*

Google News has public RSS feeds for searches, topics and local news, and many monitoring scripts start there. Two problems show up quickly:

1. **The links are not the article URLs.** Each item points to `news.google.com/rss/articles/CBMi...`, an encoded redirect. You cannot deduplicate by URL, match articles against your own database, or show the publisher's domain without decoding it, and the decoding depends on an internal Google endpoint that rate-limits by IP address.
2. **Feeds stop at about 100 items.** A search feed returns roughly the latest 100 articles. For a busy topic or a longer period, you have to split the search by date yourself.

This tutorial builds a small news monitor for a brand, a competitor or a topic. It runs a Google News search through an Apify Actor that decodes every link to the publisher's real URL, remembers what it has already delivered, and returns only new articles.

## What you need

- Node.js 18 or later.
- A free Apify account and its API token (Console, Settings, API and Integrations).
- The official client: `npm install apify-client`.

## Step 1: one search

```javascript
import { ApifyClient } from 'apify-client';

const client = new ApifyClient({ token: process.env.APIFY_TOKEN });

const run = await client.actor('ocius-data/google-news-reliable').call({
    queries: ['"heat pump"'],
    country: 'US',
    timeRange: '1d',
    maxArticlesPerQuery: 20,
    decodeUrls: true,
});

const { items } = await client.dataset(run.defaultDatasetId).listItems();
for (const a of items) {
    console.log(a.publishedAt, a.publisher, a.title, a.articleUrl);
}
```

Each row has `title` (without the publisher name Google appends), `publisher`, `articleUrl` (the real URL), `urlResolved`, `googleNewsUrl` (the original link), `publishedAt` in UTC and `rank`, the position in the feed.

The query accepts the same operators as Google News: `"exact phrase"`, `OR`, `-exclude`, `site:reuters.com` and `intitle:word`. For a brand monitor, an exact phrase plus a few exclusions usually removes most of the noise, for example `"Acme Corp" -jobs -hiring`.

`country` selects the Google News edition (more than 80 are available, for example US, GB, CO, MX, DE or IN), and `timeRange` accepts `1h`, `1d`, `7d`, `30d`, `1y` or `any`. For a fixed period, use `dateFrom` and `dateTo` instead.

## Step 2: return only new articles

The Actor removes duplicates inside one run. To skip articles delivered in earlier runs, turn on `onlyNewSinceLastRun`. The Actor then remembers, per query and edition, the articles it has delivered in a named key-value store that persists between runs, and later runs return and charge only articles not delivered before. The full script is [`javascript/google_news_monitor.mjs`](../javascript/google_news_monitor.mjs):

```javascript
const run = await client.actor('ocius-data/google-news-reliable').call({
    queries: [query],
    country,
    timeRange,
    maxArticlesPerQuery: Number(max),
    decodeUrls: true,
    onlyNewSinceLastRun: true,
    monitoringStoreName: 'google-news-alert',
}, { maxTotalChargeUsd: 0.5 });

const { items } = await client.dataset(run.defaultDatasetId).listItems();
items.sort((a, b) => b.publishedAt.localeCompare(a.publishedAt));
for (const a of items) {
    console.log(`- ${a.publishedAt.slice(0, 16).replace('T', ' ')} UTC | ${a.publisher ?? ''} | ${a.title}`);
    console.log(`  ${a.articleUrl}`);
}
```

Inside a run, duplicates are matched by real URL, Google News ID and title, so the same story reached through two Google News links is delivered once. Use a different `monitoringStoreName` for each independent monitor (one per client, for example), and delete the store in Apify Console to start over. `maxTotalChargeUsd` caps what a single run can cost.

Run it:

```bash
export APIFY_TOKEN=your_token
node javascript/google_news_monitor.mjs '"heat pump"' US 1d 20
```

An excerpt of a test run on 3 November 2026, with a limit of 5 articles:

```
5 new articles for "heat pump" (US, last 1d):
- 2026-11-03 10:57 UTC | The Cool Down | UK heat pump survey finds 82% distrust heating firms' advice, yet over half report savings
  https://www.thecooldown.com/green-home/uk-heat-pump-survey-homeowner-trust/
- 2026-11-03 09:49 UTC | pv magazine Global | Vaillant unveils 20 kW propane heat pump for large buildings
  https://www.pv-magazine.com/2026/11/03/vaillant-unveils-20-kw-propane-heat-pump-for-large-buildings/
```

Running the same command again a minute later returned 5 different articles from the same day, none of them repeated from the first run.

## Step 3: schedule it

Combine monitoring with a time range that matches how often you run it: `1d` for a daily run, `1h` for an hourly one. The time range is not part of the memory, so you can widen or narrow it later without receiving the same articles again.

To run it without your own server, save the input (with `onlyNewSinceLastRun`) as a task in Apify Console, add a schedule and connect a webhook, Slack, Google Sheets, Zapier, Make or n8n to the "Run succeeded" event. Each run then delivers only what is new since the previous one.

## Other inputs

- `topics`: Google News sections (`BUSINESS`, `TECHNOLOGY`, `SCIENCE` and others) or a topic ID.
- `locations`: local news for a city or region, for example `"Bogota"` or `"Bavaria"`.
- `includeTopHeadlines`: the home page of the selected edition.
- `fetchArticleDetails`: visits each article page and adds the meta description, the main image and the author. Google News feeds no longer include summaries, so this is the way to get one. It is slower, and some publishers block automated visits.

## Cost

At the time of writing: USD 0.002 per unique article delivered, URL decoding included. Five queries with 20 articles each cost about USD 0.20 per run. Empty searches, duplicates and failed inputs are not charged. Check the Actor page for current pricing.

## Limits worth knowing

- Topic, headline and local feeds return about 30 to 60 articles and cannot be split by date. Searches can go beyond about 100 articles: the Actor splits the date range automatically, down to one day.
- If Google rate-limits the decoding, affected rows keep the Google News link with `urlResolved: false` and the reason in `urlDecodeError`. Filter on `urlResolved` if your system needs real URLs only.
- Dates are whole days in UTC.

**Try it:** [Google News API on Apify](https://apify.com/ocius-data/google-news-reliable). The script used here is in the [examples repository](https://github.com/christianbarbosapayan-commits/apify-data-apis-examples). Feature requests are welcome in the Actor's Issues tab.
