// Job alert from Google Jobs that returns only jobs not seen in earlier runs.
//
// Usage:
//   export APIFY_TOKEN=your_token
//   node javascript/google_jobs_new_only.mjs "data engineer" "Austin, TX" 20
//   (arguments: search query, location, maximum results per query)
//
// The first run returns the current jobs and remembers them in a named
// key-value store. Later runs return only new jobs. Each unique job saved is one
// billable event, and monitoring mode adds one monitoring check event per run.

import { ApifyClient } from 'apify-client';

const [query = 'software engineer', location = '', max = '20'] = process.argv.slice(2);

const client = new ApifyClient({ token: process.env.APIFY_TOKEN });

const run = await client.actor('ocius-data/google-jobs-reliable').call({
    queries: [query],
    location,
    country: 'US',
    datePosted: 'week',
    maxResultsPerQuery: Number(max),
    onlyNewSinceLastRun: true,
    monitoringStoreName: 'google-jobs-alert',
    includeDescription: false,
});

if (run.status !== 'SUCCEEDED') {
    console.error(`Run finished with status ${run.status}: https://console.apify.com/view/runs/${run.id}`);
    process.exit(1);
}

const { items } = await client.dataset(run.defaultDatasetId).listItems();
console.log(`${items.length} new jobs for "${query}"${location ? ` in ${location}` : ''}:`);
for (const job of items) {
    const salary = job.salaryRaw ? ` | ${job.salaryRaw}` : '';
    console.log(`- ${job.title} | ${job.company} | ${job.location ?? ''}${salary} | ${job.applyLink ?? ''}`);
}
