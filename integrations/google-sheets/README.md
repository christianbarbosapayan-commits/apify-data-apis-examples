# Apify Runner for Google Sheets

[`ApifyRunner.gs`](ApifyRunner.gs) adds an **Apify** menu to a Google Sheet. It runs any Actor synchronously and writes the dataset to the active sheet: one row per result, one column per field. Nested fields are written as JSON text.

## Install (3 minutes)

1. Open the spreadsheet and select **Extensions > Apps Script**.
2. Replace the contents of `Code.gs` with [`ApifyRunner.gs`](ApifyRunner.gs) and save.
3. Reload the spreadsheet. The **Apify** menu appears next to **Help**.
4. Select **Apify > Set API token** and paste your token from Apify Console > Settings > API & Integrations. Google asks you to authorize the script the first time: it needs access to the spreadsheet and to external requests (`UrlFetchApp`).

The token is saved in your user properties. It is not written to the sheet or the code, and other editors of the spreadsheet cannot read it.

## Use

1. Open the tab where you want the results. **Its contents are replaced.**
2. Select **Apify > Run Actor and write results to this sheet**.
3. Enter the Actor, for example `ocius-data/google-news-reliable`, and its input as JSON, for example:

   ```json
   {"queries": ["heat pump"], "timeRange": "7d", "maxArticlesPerQuery": 20}
   ```

   Leave the input empty to use the Actor defaults. Each Actor page in Apify Store shows its input fields.

4. **Apify > Run the last Actor again** repeats the last Actor and input of this spreadsheet. To refresh the data automatically, open **Apps Script > Triggers** and add a time-driven trigger for the function `runLast`.

## Limits

- The script uses the synchronous endpoint [`run-sync-get-dataset-items`](https://docs.apify.com/api/v2/act-run-sync-get-dataset-items-post), which waits up to 300 seconds. Longer runs return HTTP 408 and the script shows a message: lower the limits in the input (for example `maxResults`, `maxHotels` or `maxPages`).
- Apps Script stops any execution after 6 minutes ([quotas](https://developers.google.com/apps-script/guides/services/quotas)).
- Each run returns and charges at most 1,000 results (`MAX_ITEMS` at the top of the script). Cells longer than 50,000 characters are cut.
