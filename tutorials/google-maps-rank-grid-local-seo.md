# Google Maps rank grid tracker with an API: a local SEO heatmap in JavaScript

*Disclosure: I build and maintain the Apify Actor used in this tutorial (`ocius-data/google-maps-rank-grid`). The geo-grid method is the same one used by Local Falcon, BrightLocal and Local Viking; the code below uses our Actor.*

A business does not have one Google Maps ranking. A dentist can be first for "dentist" when the searcher stands next to the clinic and invisible ten blocks away, because Google ranks local results by the position of the map. That is why local SEO agencies measure rankings on a **geo-grid**: the same search is run from every point of a grid around the business, and the ranks are drawn as a heatmap.

This tutorial uses an Apify Actor that runs those searches and returns, for every point, the rank of the business (1 to 20) and the top 3 competitors. We will build a Node.js script that:

1. runs a grid for one business and one or more keywords,
2. saves two heatmap-ready CSV files (one for map tools, one for spreadsheets),
3. prints the average rank, the share of local voice and the competitors that appear most often in the top 3.

## What you need

- Node.js 18 or later.
- A free Apify account and its API token (Console, Settings, API and Integrations).
- The official client: `npm install apify-client`.

## Step 1: one grid

```javascript
import { ApifyClient } from 'apify-client';

const client = new ApifyClient({ token: process.env.APIFY_TOKEN });

const run = await client.actor('ocius-data/google-maps-rank-grid').call({
    businessName: 'Expert Dental - Midtown',
    keywords: ['dentist'],
    gridSize: 5,
    spacing: 1,
    distanceUnit: 'km',
});

const { items } = await client.dataset(run.defaultDatasetId).listItems();
for (const p of items.filter((r) => r.rowType === 'point')) {
    console.log(p.row, p.col, p.rank ?? 'not in top 20', p.top1Name);
}
```

How the business is identified matters:

- `businessName` is looked up on Google Maps to get its place ID and location, and the grid is centred on it.
- `mapsUrl` (the listing link) is the most precise way to target one branch of a chain.
- `placeId` matches exactly; with a place ID only, also give the centre (`centerLat` and `centerLng`, or `centerAddress`).

The grid covers `(gridSize - 1) × spacing` per side: a 5x5 grid with 1 km spacing covers 4 x 4 km. Use 0.5 to 1 km in dense cities, 1 to 3 km in suburbs and 3 to 8 km for service-area businesses.

## Step 2: the rows you get

The dataset has one row per point and keyword (`rowType: "point"`) and one free summary row per keyword (`rowType: "summary"`). This is the example point row from the Actor's documentation, shortened:

```json
{
  "rowType": "point",
  "keyword": "dentist",
  "row": 3,
  "col": 3,
  "isCenter": true,
  "lat": 40.750371,
  "lng": -73.978035,
  "distanceFromCenterKm": 0,
  "rank": 1,
  "found": true,
  "inTop3": true,
  "resultsCount": 20,
  "top1Name": "Expert Dental - Midtown",
  "top2Name": "Diamond District Dental NYC - Midtown Dentist",
  "top3Name": "My NYC Dentist - 34th Street Dental",
  "matchedBy": "placeId/cid",
  "sourceUrl": "https://www.google.com/maps/search/dentist/@40.750371,-73.978035,14z?hl=en&gl=us"
}
```

Row 1 is the northernmost row and column 1 the westernmost. `rank` is null when the business is not in the first 20 results at that point. Each row also has `top3`, a list with the rank, name, place ID, rating, reviews count and category of the first three businesses. `sourceUrl` opens the same search on Google Maps, so you can check any point by hand.

The summary row has `averageRank` (over the points where the business was found), `averageTotalRank` (over all checked points, counting "not found" as 21), `shareOfLocalVoice` (the percentage of points in the top 3), `pointsInTop3`, `pointsInTop10`, `pointsNotFound` and a text `heatmap`. The heatmap from the documentation, a 5x5 grid with 1 km spacing:

```
  1   1   1   1  --
  1   1   1   2  --
  1   1 [ 1]  1  --
  2   2   1  --  --
 --  --  --  --  --
```

The centre is in brackets and `--` means not in the first 20. This business holds the top spot across the north and west of its area and drops out of the first 20 along the east and south edges, which is where a local SEO plan would start.

## Step 3: heatmap-ready CSV files

The full script is [`javascript/maps_rank_grid_heatmap.mjs`](../javascript/maps_rank_grid_heatmap.mjs) in the examples repository:

```bash
export APIFY_TOKEN=your_token
node javascript/maps_rank_grid_heatmap.mjs "Expert Dental - Midtown" "dentist,emergency dentist" 5 1 mi
node javascript/maps_rank_grid_heatmap.mjs "Your Business Name" "odontologo" 7 1 km es co
```

It writes two files:

- `rank_grid_points.csv`: one row per point and keyword with `lat`, `lng`, `rank` and `heatmapRank`. Load it into Looker Studio, Tableau or Kepler.gl and colour the points by `heatmapRank`.
- `rank_grid_matrix.csv`: the grid as a table, north on top, one row per grid row. Paste it into Google Sheets or Excel and apply a colour scale (green for 1, red for 21).

`heatmapRank` is the rank, or 21 when the business is not in the first 20, the same convention as `averageTotalRank`. Points that failed are left empty, so they do not look like bad rankings.

The script also counts how often each competitor appears in the top 3 across the grid, from the `top3` list of each point. Those are the businesses to study: their categories, reviews and listing details.

## Step 4: track it every week

Save the input as a task in Apify Console and schedule it weekly, or run the script with cron. Compare `averageTotalRank` (lower is better) and `shareOfLocalVoice` between runs. Keep the same grid, spacing and `zoom` across runs: zoom changes how far Google looks around each point, and changing it breaks the comparison.

## Cost

The Actor charges one `grid-point` event per point and keyword with Google results, with no start fee. Failed points, points where Google lists no business, the summary rows and the business lookup are free. Points per run = grid size × grid size × keywords:

| Scan | Points |
|---|---|
| 5x5, 1 keyword | 25 |
| 7x7, 1 keyword | 49 |
| 9x9, 1 keyword | 81 |
| 7x7, 5 keywords | 245 |

Multiply the points by the price of the `grid-point` event on the Actor's pricing tab. The script passes a cost cap of USD 1 per run; raise it for large grids with several keywords.

## Limits worth knowing

- Ranks cover the first 20 Google Maps results. A business below position 20 is reported as not found.
- Google also ranks by where the searcher's IP is, and results move during the day. Compare trends over several runs, not single points.
- Only listing data is collected: no reviews, reviewer names, phone numbers or e-mails.

**Try it:** [Google Maps Rank Grid Tracker on Apify](https://apify.com/ocius-data/google-maps-rank-grid). The script used here is in the [examples repository](https://github.com/christianbarbosapayan-commits/apify-data-apis-examples). Feature requests are welcome in the Actor's Issues tab.
