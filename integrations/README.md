# Integration templates

Ready-to-import templates that connect the [ocius-data](https://apify.com/ocius-data) Actors to n8n, Google Sheets, Make, Zapier and your own server. Each template keeps your Apify API token in a credential, a user property or an environment variable, never in the file.

| Platform | What you get | Files |
|---|---|---|
| n8n | Seven workflows you import from a file or a URL | [`n8n/`](n8n/) |
| Google Sheets | An Apps Script menu that runs any Actor and writes the results to the sheet | [`google-sheets/`](google-sheets/) |
| Make | Step-by-step scenario guide with the official Apify app | [`make.md`](make.md) |
| Zapier | Step-by-step Zap guide with the official Apify app | [`zapier.md`](zapier.md) |
| Webhooks | A Node.js receiver for the "run finished" webhook that fetches the dataset | [`webhook/receiver.mjs`](webhook/receiver.mjs) |

## n8n workflows

The workflows use the Apify node maintained by Apify (`@apify/n8n-nodes-apify`, operation **Run an Actor and Get Dataset**).

| Workflow | Actor | Schedule and result |
|---|---|---|
| [`google-jobs-new-jobs-to-slack.json`](n8n/google-jobs-new-jobs-to-slack.json) | [Google Jobs API](https://apify.com/ocius-data/google-jobs-reliable) | Daily. Posts only the jobs not seen in earlier runs to Slack |
| [`google-news-monitor-to-slack.json`](n8n/google-news-monitor-to-slack.json) | [Google News API](https://apify.com/ocius-data/google-news-reliable) | Hourly. Posts only new articles, with the publisher's real URL, to Slack |
| [`google-flights-cheapest-date-email.json`](n8n/google-flights-cheapest-date-email.json) | [Google Flights API](https://apify.com/ocius-data/google-flights-prices) | Daily. Emails the cheapest departure dates of a route over the next 30 to 60 days |
| [`google-hotels-calendar-to-sheets.json`](n8n/google-hotels-calendar-to-sheets.json) | [Google Hotels Prices API](https://apify.com/ocius-data/google-hotels-reliable) | Weekly. Appends a price calendar (hotel by check-in date) to Google Sheets |
| [`ats-jobs-new-jobs-to-slack.json`](n8n/ats-jobs-new-jobs-to-slack.json) | [ATS Jobs Scraper](https://apify.com/ocius-data/ats-jobs-scraper) | Daily. Posts only the jobs that appeared since the last run on the career sites you list (Greenhouse, Lever, Ashby, Workday and more) to Slack |
| [`google-ads-transparency-changes-to-slack.json`](n8n/google-ads-transparency-changes-to-slack.json) | [Google Ads Transparency Center API](https://apify.com/ocius-data/google-ads-transparency-reliable) | Daily. Posts new, stopped and resumed competitor ads to Slack |
| [`seo-site-audit-broken-links-email.json`](n8n/seo-site-audit-broken-links-email.json) | [Website SEO Audit and Broken Link Checker](https://apify.com/ocius-data/seo-site-audit) | Weekly. Emails every broken link with the page it is on |

**Install**

1. Install the Apify node. Self-hosted n8n: **Settings > Community nodes > Install**, package `@apify/n8n-nodes-apify`. n8n Cloud: search "Apify" in the nodes panel and select **Install node** (the instance owner must allow verified community nodes in the Cloud Admin Panel).
2. In a new workflow, open the workflow menu (three dots) and select **Import from URL**. Paste the raw URL of a template, for example:
   `https://raw.githubusercontent.com/christianbarbosapayan-commits/apify-data-apis-examples/main/integrations/n8n/google-news-monitor-to-slack.json`
   Or download the file and select **Import from File**.
3. Open the **Run Actor** node and create an **Apify API** credential with your token from Apify Console > Settings > API & Integrations. Then set the Slack, email or Google Sheets credential in the last node.
4. Edit the Actor input in the **Run Actor** node and test the workflow with **Execute workflow** before you activate it.

Every workflow has a note on the canvas with these steps, and the **Run Actor** node sets **Maximum Cost per Run (USD)** so a test cannot spend more than a dollar or two. The monitoring workflows (jobs, news, ads) keep their state in a named key-value store in your Apify account, so each run returns only what changed and you pay only for that.

If you cannot install community nodes, use an **HTTP Request** node instead: method `POST`, URL `https://api.apify.com/v2/acts/ocius-data~<actor-name>/run-sync-get-dataset-items`, a **Header Auth** credential with the name `Authorization` and the value `Bearer <your token>`, and the Actor input as the JSON body. This endpoint waits up to 300 seconds; longer runs return HTTP 408 ([API reference](https://docs.apify.com/api/v2/act-run-sync-get-dataset-items-post)).

## Webhook receiver

[`webhook/receiver.mjs`](webhook/receiver.mjs) is a dependency-free Node.js server that receives the Apify webhook when a run succeeds and downloads the run's dataset.

```bash
APIFY_TOKEN=your_token WEBHOOK_SECRET=a-long-random-string node integrations/webhook/receiver.mjs
```

In Apify Console, open the Actor or saved task, go to **Integrations**, and add an HTTP webhook for the event **ACTOR.RUN.SUCCEEDED** with the URL `https://your-host.example.com/apify-webhook?secret=a-long-random-string`. The receiver checks the secret, answers 200 at once (Apify waits at most 2 minutes and retries failed calls), ignores repeated deliveries by their `X-Apify-Webhook-Dispatch-Id` header, and reads `resource.defaultDatasetId` from the default payload. Payload reference: [webhook actions](https://docs.apify.com/platform/integrations/webhooks/actions) and [events](https://docs.apify.com/platform/integrations/webhooks/events).
