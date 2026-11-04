# Find the cheapest fuel near any location with official open data (Spain, France, EU) in Python

*Disclosure: I build and maintain the Apify Actor used in this tutorial (`ocius-data/fuel-prices-official`). The data itself is government open data that you can also download from each publisher; the Actor normalizes it into one schema.*

Fleet managers, logistics teams and price comparison apps ask the same question many times a day: where is the cheapest diesel near this point, and is the price going up or down? Spain and France publish the price of every petrol station as open data, but in two different formats, with different fuel names, and France without station names. The European Commission publishes weekly national averages for every EU country in a third format.

This tutorial uses an Apify Actor that reads those official sources and returns one row per price, with the station address, coordinates, the source and the licence. We will build a Python script that:

1. runs a radius search around a point for one fuel,
2. lists the cheapest stations of the latest snapshot and saves every price to CSV,
3. optionally prints the lowest and median price of the area for each day or week.

## What you need

- Python 3.11 or later.
- A free Apify account and its API token (Console, Settings, API and Integrations).
- The official client, version 3.x: `pip install "apify-client>=3"`.

## Step 1: stations around a point

```python
import os
from apify_client import ApifyClient

client = ApifyClient(os.environ["APIFY_TOKEN"])

run = client.actor("ocius-data/fuel-prices-official").call(run_input={
    "countries": ["ES"],
    "fuelTypes": ["diesel"],
    "latitude": 41.3874,
    "longitude": 2.1686,
    "radiusKm": 5,
})

rows = list(client.dataset(run.default_dataset_id).iterate_items())
for r in sorted(rows, key=lambda r: r["price"])[:5]:
    print(r["price"], r["currency"], r["stationName"], r["address"], r["distanceKm"])
```

With a radius search, rows come sorted by distance and carry `distanceKm`. Other ways to limit the area are `regions` (a Spanish province or community, a French department or region, for example `Madrid` or `FR:69`) and `postalCodes` (a full code or its first digits).

This is the example station row from the Actor's documentation, shortened:

```json
{
  "level": "station",
  "country": "ES",
  "stationId": "9020",
  "stationName": "GRATSA",
  "address": "CASANOVA 23",
  "city": "BARCELONA",
  "postalCode": "08011",
  "latitude": 41.383083,
  "longitude": 2.161861,
  "distanceKm": 0.739,
  "fuelType": "diesel",
  "fuelName": "Diesel (B7, standard)",
  "price": 1.959,
  "currency": "EUR",
  "unit": "L",
  "priceDate": "2026-11-02",
  "isCurrent": true,
  "saleType": "public",
  "license": "CC BY 4.0",
  "attribution": "Source: Ministerio para la Transición Ecológica y el Reto Demográfico, Geoportal de Gasolineras (CC BY 4.0)."
}
```

Details that matter:

- `price` includes taxes, in `EUR` per litre (`kg` for CNG, LNG and hydrogen in Spain).
- `stationId` is the ID in the official register and stays the same over time, so you can join history on it.
- `stationName` is null in France: the source publishes only the address.
- `saleType` is `public` or `restricted` in Spain (restricted means fleet or members only), and `road` or `motorway` in France.
- `maxPriceAgeDays` (default 30) leaves out stations that stopped reporting.

## Step 2: the cheapest stations, saved to CSV

The full script is [`python/cheapest_fuel_nearby.py`](../python/cheapest_fuel_nearby.py) in the examples repository:

```bash
export APIFY_TOKEN=your_token
python python/cheapest_fuel_nearby.py 41.3874 2.1686                        # central Barcelona, diesel, 5 km
python python/cheapest_fuel_nearby.py 40.4168 -3.7038 --fuel gasoline95 --radius 3 --top 5
python python/cheapest_fuel_nearby.py 44.8378 -0.5792 --country FR --fuel diesel
```

It drops Spanish stations restricted to fleets or members (add `--include-restricted` to keep them), sorts the latest snapshot by price and then distance, prints the cheapest stations and the price spread of the area, and writes every price to `fuel_prices.csv`. For French stations it shows the address instead of the missing name.

At the end it prints the attribution text of each source. The licences (CC BY 4.0 in Spain, Licence Ouverte 2.0 in France, the Commission reuse decision for the EU) allow commercial reuse with attribution, so show that text wherever you publish the prices.

## Step 3: a price trend for the area

Add `--trend-days` to fetch one snapshot per day (or per week with `--weekly`) and print the lowest and median price of the area for each date:

```bash
python python/cheapest_fuel_nearby.py 41.3874 2.1686 --trend-days 28 --weekly
```

This is the same input as the documented example "diesel within 5 km of central Barcelona, once a week for the last month". Spain keeps daily snapshots since 2007; France keeps daily files for about the last 30 days. Station history is limited to 366 days per run.

For country-level trends, use national averages instead of stations. The weekly European Commission series covers the EU-27, the EU and the euro area since 2005:

```python
run = client.actor("ocius-data/fuel-prices-official").call(run_input={
    "countries": ["DE", "IT", "PL"],
    "fuelTypes": ["diesel", "gasoline95"],
    "dataLevel": "national",
    "startDate": "2025-01-01",
    "endDate": "2025-12-31",
})
```

National rows have `level: "national"`, and `priceDate` is the Monday of the bulletin week.

## Cost

The Actor charges one `price-record` event per row saved (one fuel at one station or country on one date), with no start fee. Failed requests, dates the source no longer keeps, prices removed by your filters and the run summary are free. Rows per run = stations × fuels × dates. Approximate rows from the Actor's documentation:

| Scenario | Rows |
|---|---|
| Diesel within 5 km of central Barcelona, today | 55 |
| Madrid province, diesel and gasoline 95, today | 1,700 |
| All of Spain, diesel only, today | 11,200 |
| Diesel within 5 km of central Barcelona, daily for 31 days | 1,600 |
| Weekly diesel average for all 27 EU countries, one year | 1,400 |

Multiply the rows by the price of the `price-record` event on the Actor's pricing tab. The script also sets `maxRecords` and a cost cap per run.

## Limits worth knowing

- Station-level data covers Spain and France. Other EU countries return weekly national averages; Germany and Italy at station level are planned.
- France does not publish station names or brands, and its daily history covers about the last 30 days.
- National averages are weighted by each country's own method, so countries are not strictly comparable.

**Try it:** [Fuel Prices API on Apify](https://apify.com/ocius-data/fuel-prices-official). The script used here is in the [examples repository](https://github.com/christianbarbosapayan-commits/apify-data-apis-examples). Feature requests are welcome in the Actor's Issues tab.
