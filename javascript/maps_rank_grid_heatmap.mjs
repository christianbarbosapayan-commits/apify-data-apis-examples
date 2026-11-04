// Local SEO geo-grid: where a business ranks on Google Maps at every point of a grid,
// saved as two heatmap-ready CSV files.
//
// Usage:
//   export APIFY_TOKEN=your_token
//   node javascript/maps_rank_grid_heatmap.mjs "Expert Dental - Midtown" "dentist,emergency dentist" 5 1 mi
//   node javascript/maps_rank_grid_heatmap.mjs "Your Business Name" "odontologo" 7 1 km es co
//   (arguments: business name, comma-separated keywords, grid size 3|5|7|9, spacing, unit km|mi,
//    language code, two-letter country code)
//
// Output files:
//   rank_grid_points.csv  one row per point and keyword with lat, lng and rank, for map
//                         tools such as Looker Studio, Tableau or Kepler.gl
//   rank_grid_matrix.csv  one row per grid row and keyword, one column per grid column,
//                         north on top, ready for conditional formatting in Sheets or Excel
// In both files a business that is not in the first 20 results gets heatmapRank 21,
// the same convention the Actor uses for averageTotalRank.
//
// Points per run = grid size x grid size x keywords. Each point checked with
// Google results is one billable event; failed points and the summary rows are
// free. The run below has a cost cap of USD 1; raise it for large grids with
// several keywords. Check the Actor page for current pricing.

import { writeFileSync } from 'node:fs';
import { ApifyClient } from 'apify-client';

const [businessName = 'Expert Dental - Midtown', keywordList = 'dentist', size = '5', spacing = '1', unit = 'km', language = 'en', country = 'us'] = process.argv.slice(2);
const keywords = keywordList.split(',').map((k) => k.trim()).filter(Boolean);
const gridSize = Number(size);

const client = new ApifyClient({ token: process.env.APIFY_TOKEN });

const run = await client.actor('ocius-data/google-maps-rank-grid').call({
    businessName,
    keywords,
    gridSize,
    spacing: Number(spacing),
    distanceUnit: unit,
    language,
    country,
}, { maxTotalChargeUsd: 1 });

if (run.status !== 'SUCCEEDED') {
    console.error(`Run finished with status ${run.status}: https://console.apify.com/view/runs/${run.id}`);
    process.exit(1);
}

const { items } = await client.dataset(run.defaultDatasetId).listItems();
const points = items.filter((r) => r.rowType === 'point');
const summaries = items.filter((r) => r.rowType === 'summary');
if (points.length === 0) {
    console.error('No grid point was checked. See the RUN_SUMMARY record of the run in Apify Console.');
    process.exit(1);
}

const csvCell = (v) => {
    const s = v == null ? '' : String(v);
    return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
};
const toCsv = (rows) => rows.map((r) => r.map(csvCell).join(',')).join('\n') + '\n';

// Long format: one row per point and keyword.
const pointRows = [['keyword', 'row', 'col', 'lat', 'lng', 'distanceFromCenterKm', 'rank', 'heatmapRank', 'inTop3', 'top1Name', 'top2Name', 'top3Name', 'sourceUrl']];
for (const p of points) {
    pointRows.push([p.keyword, p.row, p.col, p.lat, p.lng, p.distanceFromCenterKm, p.rank, p.rank ?? 21, p.inTop3, p.top1Name, p.top2Name, p.top3Name, p.sourceUrl]);
}
writeFileSync('rank_grid_points.csv', toCsv(pointRows));

// Wide format: the grid as a matrix. Failed points stay empty.
const matrixRows = [['keyword', 'row', ...Array.from({ length: gridSize }, (_, i) => `col${i + 1}`)]];
for (const keyword of keywords) {
    for (let row = 1; row <= gridSize; row++) {
        const cells = Array.from({ length: gridSize }, (_, i) => {
            const p = points.find((x) => x.keyword === keyword && x.row === row && x.col === i + 1);
            return p ? (p.rank ?? 21) : '';
        });
        matrixRows.push([keyword, row, ...cells]);
    }
}
writeFileSync('rank_grid_matrix.csv', toCsv(matrixRows));

for (const s of summaries) {
    console.log(`\n${s.keyword}: ${s.pointsChecked} points checked, ${s.pointsFailed} failed`);
    console.log(`  Average rank where found: ${s.averageRank ?? 'not found'} | average total rank: ${s.averageTotalRank}`);
    console.log(`  Share of local voice (top 3): ${s.shareOfLocalVoice}% | points in top 3: ${s.pointsInTop3} | in top 10: ${s.pointsInTop10} | not found: ${s.pointsNotFound}`);
    console.log(s.heatmap);

    // Businesses that appear most often in the top 3 across the grid.
    const counts = new Map();
    for (const p of points.filter((x) => x.keyword === s.keyword)) {
        for (const c of p.top3 ?? []) counts.set(c.name, (counts.get(c.name) ?? 0) + 1);
    }
    const top = [...counts.entries()].sort((a, b) => b[1] - a[1]).slice(0, 5);
    console.log('  Most frequent in the top 3:');
    for (const [name, n] of top) console.log(`    ${n} points | ${name}`);
}
console.log('\nSaved rank_grid_points.csv and rank_grid_matrix.csv');
