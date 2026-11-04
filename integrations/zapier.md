# Zapier: send ocius-data results to any app

This guide uses the official **Apify** app in Zapier ([Apify documentation](https://docs.apify.com/platform/integrations/zapier)). The Apify documentation describes no importable Zap file, so this is a step-by-step guide.

## Connect Apify

When a Zap step asks for an account, select **Connect to Apify**, choose your Apify account and select **Allow Access**.

## Recommended Zap: run on a schedule in Apify, deliver with Zapier

A synchronous **Run Actor** action in Zapier has a hard timeout of 30 seconds, and many runs take longer. Let Apify run the Actor and use Zapier to deliver the results:

1. In Apify Console, open the Actor (for example [Google Jobs API](https://apify.com/ocius-data/google-jobs-reliable)), enter the input and save it as a **task**. Add a **schedule** to the task, for example daily at 08:00. Turn on the monitoring option of the Actor if it has one (`onlyNewSinceLastRun` for jobs and news, `monitorChanges` for ads), so each run returns only what changed.
2. In Zapier, create a Zap with the trigger **Apify > Finished task run** and select the task.
3. Add the search **Apify > Fetch dataset items** and map the dataset ID of the run from the trigger.
4. Add the action you need: a Slack message, a Google Sheets row, an email or a CRM record. Map the fields of each item (see "Output fields" on the Actor page).
5. Test the Zap with a finished run and turn it on.

To react to runs of an Actor rather than a task, use the trigger **Finished Actor run**.

## Quick runs

For a run that finishes in under 30 seconds (for example one Google News query with `maxArticlesPerQuery` of 20), you can use the action **Apify > Run Actor** after any trigger and run it synchronously. Keep the limits in the input small.

## Other steps of the Apify app

- Actions: **Run Task**, **Scrape Single URL**, **Set Key-Value Store Record**.
- Searches: **Find last Actor run**, **Find last task run**, **Get Key-Value Store Record**. Use **Get Key-Value Store Record** to read the `INSIGHTS` or `RUN_SUMMARY` records that most ocius-data Actors write at the end of each run.
