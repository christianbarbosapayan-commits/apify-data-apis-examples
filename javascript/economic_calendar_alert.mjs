// Alert of the upcoming high-impact economic releases (CPI, jobs report, GDP,
// retail sales, central bank decisions), from official agency calendars.
//
// Usage:
//   export APIFY_TOKEN=your_token
//   export SLACK_WEBHOOK_URL=https://hooks.slack.com/services/...   # optional
//   node javascript/economic_calendar_alert.mjs 7 America/New_York US,EA
//   (arguments: days ahead, IANA time zone for the times shown, countries US|EA|GB|CA|AU; empty = all)
//   Add --only-new to alert only events not alerted in earlier runs (kept in economic_calendar_seen.json).
//
// Run it every morning (cron, Task Scheduler or an Apify schedule). Without
// SLACK_WEBHOOK_URL the alert is printed to the console. Each event saved is
// one billable event; filters are applied before saving, so you pay only for
// the high-importance releases you asked for. Check the Actor page for current pricing.

import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { ApifyClient } from 'apify-client';

const flags = process.argv.slice(2).filter((a) => a.startsWith('--'));
const [days = '7', timezone = 'UTC', countryList = ''] = process.argv.slice(2).filter((a) => !a.startsWith('--'));
const onlyNew = flags.includes('--only-new');
const countries = countryList.split(',').map((c) => c.trim().toUpperCase()).filter(Boolean);
const SEEN_FILE = 'economic_calendar_seen.json';

const client = new ApifyClient({ token: process.env.APIFY_TOKEN });

const run = await client.actor('ocius-data/economic-calendar').call({
    dateFrom: 'today',
    dateTo: `+${Number(days)}d`,
    countries,
    importance: ['high'],
    releaseStatus: 'scheduled',
    includeValues: true,
    timezone,
}, { maxTotalChargeUsd: 0.5 });

if (run.status !== 'SUCCEEDED') {
    console.error(`Run finished with status ${run.status}: https://console.apify.com/view/runs/${run.id}`);
    process.exit(1);
}

const { items } = await client.dataset(run.defaultDatasetId).listItems();
items.sort((a, b) => a.datetimeUtc.localeCompare(b.datetimeUtc));

// eventId stays the same across runs, even when a release is rescheduled.
const seen = new Set(onlyNew && existsSync(SEEN_FILE) ? JSON.parse(readFileSync(SEEN_FILE, 'utf8')) : []);
const events = onlyNew ? items.filter((e) => !seen.has(e.eventId)) : items;

const fmt = new Intl.DateTimeFormat('en-GB', {
    timeZone: timezone, weekday: 'short', day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit', hour12: false,
});
const lines = events.map((e) => {
    const period = e.referencePeriod ? ` (${e.referencePeriod})` : '';
    const previous = e.previous != null ? ` | previous ${e.previous}${e.unit === '%' ? '%' : ` ${e.unit ?? ''}`}` : '';
    const flagsText = [e.timeType === 'standard' ? 'usual time' : '', e.dateStatus === 'provisional' ? 'provisional date' : ''].filter(Boolean).join(', ');
    return `${fmt.format(new Date(e.datetimeUtc))} | ${e.country} ${e.currency} | ${e.event}${period}${previous}${flagsText ? ` [${flagsText}]` : ''}`;
});

const header = `${events.length} ${onlyNew ? 'new ' : ''}high-impact releases in the next ${days} days (times in ${timezone}):`;
const text = [header, ...lines].join('\n');

if (events.length === 0) {
    console.log(header);
} else if (process.env.SLACK_WEBHOOK_URL) {
    const res = await fetch(process.env.SLACK_WEBHOOK_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text }),
    });
    console.log(res.ok ? `Alert sent to Slack (${events.length} events).` : `Slack returned ${res.status}.`);
} else {
    console.log(text);
}

if (onlyNew) {
    for (const e of events) seen.add(e.eventId);
    writeFileSync(SEEN_FILE, JSON.stringify([...seen]));
}
