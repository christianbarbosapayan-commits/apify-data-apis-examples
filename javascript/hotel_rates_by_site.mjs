// Hotel rates for one destination and stay, with the price on each booking site.
//
// Usage:
//   export APIFY_TOKEN=your_token
//   node javascript/hotel_rates_by_site.mjs "Cartagena, Colombia" 2026-12-10 2026-12-13 10
//   (arguments: destination, check-in, check-out, maximum hotels)
//   Add --no-sites to skip the price per booking site (cheaper and faster).
//
// Prices are totals for the stay, taxes and fees included, in USD for 2 adults.
// Each hotel saved with a price is one billable event; with the price per
// booking site the event costs more. Check the Actor page for current pricing.

import { ApifyClient } from 'apify-client';

const flags = process.argv.slice(2).filter((a) => a.startsWith('--'));
const [destination = 'Bogotá', checkIn = '', checkOut = '', max = '10'] = process.argv.slice(2).filter((a) => !a.startsWith('--'));
const withSites = !flags.includes('--no-sites');

const client = new ApifyClient({ token: process.env.APIFY_TOKEN });

const run = await client.actor('ocius-data/google-hotels-reliable').call({
    destinations: [destination],
    checkIn,
    checkOut,
    adults: 2,
    currency: 'USD',
    country: 'US',
    maxHotels: Number(max),
    includeProviderPrices: withSites,
}, { maxTotalChargeUsd: 0.5 });

if (run.status !== 'SUCCEEDED') {
    console.error(`Run finished with status ${run.status}: https://console.apify.com/view/runs/${run.id}`);
    process.exit(1);
}

const { items } = await client.dataset(run.defaultDatasetId).listItems();
const hotels = items.filter((h) => h.priceTotal != null).sort((a, b) => a.priceTotal - b.priceTotal);
if (hotels.length === 0) {
    console.error('No hotels with a price were found. See the run summary in Apify Console.');
    process.exit(1);
}

const { checkIn: inDate, checkOut: outDate, nights } = hotels[0];
console.log(`${hotels.length} hotels in ${destination}, ${inDate} to ${outDate} (${nights} nights), cheapest first:`);
for (const h of hotels) {
    const stars = h.stars ? `${h.stars}*` : '-';
    const rating = h.rating ? `${h.rating}/5 (${h.reviewsCount ?? 0})` : 'no rating';
    console.log(`- ${h.name} | ${stars} | ${rating} | ${h.priceTotal} ${h.currency} total (${h.pricePerNight} per night) on the results page`);
    if (withSites && h.providers?.length) {
        // Gap between the cheapest and the most expensive site for the same stay.
        // The hotel page is read after the results page, so its prices can differ slightly.
        const prices = h.providers.map((p) => p.priceTotal).filter((p) => p != null);
        const spread = Math.max(...prices) - Math.min(...prices);
        const official = h.providers.find((p) => p.isOfficialSite);
        const officialText = official ? `, official site ${official.priceTotal}` : '';
        console.log(`    ${h.providers.length} booking sites: cheapest ${h.cheapestProvider} ${Math.min(...prices)}${officialText}, spread ${spread.toFixed(2)}`);
    }
}
