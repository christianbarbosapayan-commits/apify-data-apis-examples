// Google Trends "Trending now" feed for one country.
//
// Usage:
//   export APIFY_TOKEN=your_token
//   node javascript/trending_now_feed.mjs US 24 25
//   (arguments: country or region code, past hours 4|24|48|168, maximum searches)
//
// Schedule it hourly to keep a feed of what people are searching for right now.
// Each trending search saved is one billable event.

import { ApifyClient } from 'apify-client';

const [geo = 'US', hours = '24', max = '25'] = process.argv.slice(2);

const client = new ApifyClient({ token: process.env.APIFY_TOKEN });

const run = await client.actor('ocius-data/google-trends-reliable').call({
    mode: 'trendingNow',
    geo,
    trendingHours: String(hours), // the input schema expects a string: "4", "24", "48" or "168"
    maxTrendingSearches: Number(max),
});

if (run.status !== 'SUCCEEDED') {
    console.error(`Run finished with status ${run.status}: https://console.apify.com/view/runs/${run.id}`);
    process.exit(1);
}

const { items } = await client.dataset(run.defaultDatasetId).listItems();
console.log(`Trending now in ${geo}, past ${hours} hours:`);
for (const item of items) {
    console.log(`${String(item.rank).padStart(3)}. ${item.searchTerm} | ${item.searchVolumeLabel ?? ''} | +${item.increasePercent ?? '?'}%`);
}
