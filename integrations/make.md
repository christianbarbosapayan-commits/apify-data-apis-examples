# Make: run an ocius-data Actor in a scenario

This guide uses the official **Apify** app in Make ([Apify documentation](https://docs.apify.com/platform/integrations/make)). It does not include a blueprint file, because the Apify documentation does not describe one; the steps below take about five minutes.

## Connect Apify

1. In a new scenario, add a module and search for **Apify**.
2. When Make asks for a connection, choose **OAuth** (recommended) or an **Apify API token** copied from Apify Console > Settings > API & Integrations.

## Option A: short runs (up to the timeout of your Make plan)

Use this for runs that finish in a minute or two, such as a Google News search, a Google Jobs query with a small limit, or a single flight route.

1. **Trigger:** the Make scheduler, for example every day at 08:00.
2. **Apify > Run an Actor.** Select the Actor (for example `ocius-data/google-news-reliable`), paste the input JSON and set **Run synchronously** to **Yes**, so the module waits for the run to finish.
3. **Apify > Get Dataset Items.** Map the default dataset ID from the output of the previous module. Each dataset item becomes a bundle.
4. **Destination:** add the Google Sheets, Slack, email or CRM module you need and map the fields. The field names are listed in the "Output fields" section of each Actor page.

Make applies a timeout to synchronous runs that depends on your plan. If the run takes longer, use option B.

## Option B: long or scheduled runs

Use this for crawls and larger jobs, such as the SEO site audit, a hotel price calendar or competitor ad monitoring.

1. In Apify Console, save the input as a **task** and add a **schedule** (for example daily). The monitoring options of the Actors (only new jobs, only new articles, new and stopped ads) make each scheduled run charge only for what changed.
2. In Make, start the scenario with **Apify > Watch Task Runs** (or **Watch Actor Runs**). It fires when the selected run finishes.
3. **Apify > Get Dataset Items** with the default dataset ID of the run that triggered the scenario.
4. Add the destination module.

## Example inputs

| Actor | Input |
|---|---|
| `ocius-data/google-jobs-reliable` | `{"queries": ["data analyst"], "location": "Austin, TX", "maxResultsPerQuery": 50, "onlyNewSinceLastRun": true}` |
| `ocius-data/google-news-reliable` | `{"queries": ["heat pump"], "timeRange": "1d", "onlyNewSinceLastRun": true}` |
| `ocius-data/google-ads-transparency-reliable` | `{"searchQueries": ["competitor.com"], "monitorChanges": true}` |
| `ocius-data/seo-site-audit` | `{"startUrls": [{"url": "https://www.example.com"}], "maxPages": 200}` |

Other modules of the Apify app: **Run a Task**, **Scrape Single URL** and **Make an API Call** (any endpoint of the [Apify API](https://docs.apify.com/api/v2)).
