// News monitor for a brand, competitor or topic with Google News.
//
// Usage:
//   export APIFY_TOKEN=your_token
//   node javascript/google_news_monitor.mjs "\"heat pump\"" US 1d 20
//   (arguments: search query, edition country, time range 1h|1d|7d|30d|1y|any, maximum articles)
//
// Google News operators work in the query: "exact phrase", OR, -exclude,
// site:reuters.com, intitle:word. Each link is decoded to the publisher's real
// URL. With onlyNewSinceLastRun, the Actor remembers the articles it delivered
// in a named key-value store: the first run returns the current articles, and
// later runs return (and charge) only articles not delivered before. Each unique
// article delivered is one billable event.

import { ApifyClient } from 'apify-client';

const [query = 'artificial intelligence', country = 'US', timeRange = '1d', max = '20'] = process.argv.slice(2);

const client = new ApifyClient({ token: process.env.APIFY_TOKEN });

const run = await client.actor('ocius-data/google-news-reliable').call({
    queries: [query],
    country,
    timeRange,
    maxArticlesPerQuery: Number(max),
    decodeUrls: true,
    onlyNewSinceLastRun: true,
    monitoringStoreName: 'google-news-alert',
}, { maxTotalChargeUsd: 0.5 });

if (run.status !== 'SUCCEEDED') {
    console.error(`Run finished with status ${run.status}: https://console.apify.com/view/runs/${run.id}`);
    process.exit(1);
}

const { items } = await client.dataset(run.defaultDatasetId).listItems();
items.sort((a, b) => b.publishedAt.localeCompare(a.publishedAt));

console.log(`${items.length} new articles for ${query} (${country}, last ${timeRange}):`);
for (const a of items) {
    console.log(`- ${a.publishedAt.slice(0, 16).replace('T', ' ')} UTC | ${a.publisher ?? ''} | ${a.title}`);
    console.log(`  ${a.articleUrl}`);
}
