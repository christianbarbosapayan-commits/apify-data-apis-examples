# Google Autocomplete API in Python: long-tail keyword ideas and questions to CSV

*Disclosure: I build and maintain the Apify Actor used in this tutorial (`ocius-data/google-autocomplete-keyword-ideas`). The method (alphabet soup expansion of autocomplete suggestions) works with any source of suggestions; the code below uses ours.*

Google Autocomplete is one of the best free sources of long-tail keywords: every suggestion is a phrase real people type, and the questions it suggests ("how heat pump works", "can a heat pump cool") map directly to FAQ sections, blog posts and video scripts. The problem is scale. One request returns at most 15 suggestions, so a useful list needs dozens of requests per keyword, and the unofficial endpoint blocks scripts that send them too fast.

This tutorial uses an Apify Actor that sends those requests for you (letters a-z, numbers, question words and prepositions, in Google Search, YouTube or Google Shopping), removes duplicates and returns one row per unique idea. We will build a Python script that:

1. expands one or more seed keywords,
2. writes every idea to a CSV file,
3. writes the questions to a second file for content briefs.

## What you need

- Python 3.11 or later.
- A free Apify account and its API token (Console, Settings, API and Integrations).
- The official client, version 3.x: `pip install "apify-client>=3"`.

## Step 1: one seed keyword

```python
import os
from apify_client import ApifyClient

client = ApifyClient(os.environ["APIFY_TOKEN"])

run = client.actor("ocius-data/google-autocomplete-keyword-ideas").call(run_input={
    "keywords": ["heat pump"],
    "modifiers": ["letters", "questions"],
    "countries": ["US"],
    "language": "en",
})

for idea in client.dataset(run.default_dataset_id).iterate_items():
    print(idea["suggestion"], idea["modifier"], idea["position"], idea["isQuestion"])
```

Each row is one unique idea. This is the example row from the Actor's documentation:

```json
{
  "seed": "air conditioner",
  "suggestion": "air conditioner troubleshooting",
  "source": "web",
  "modifier": "t",
  "modifierType": "letter",
  "depth": 1,
  "position": 10,
  "relevance": 555,
  "suggestionType": "QUERY",
  "query": "air conditioner t",
  "parentKeyword": null,
  "wordCount": 3,
  "isQuestion": false,
  "country": "US",
  "language": "en",
  "searchUrl": "https://www.google.com/search?q=air%20conditioner%20troubleshooting&gl=us&hl=en",
  "scrapedAt": "2026-11-01T23:45:07.865Z"
}
```

A few fields matter for keyword research:

- `modifier` and `modifierType` tell you which expansion surfaced the idea (`t` and `letter` above). They are null for suggestions of the keyword itself.
- `position` is the place in Google's list for that one request, and `relevance` is Google's own score. Compare `relevance` within a request, not across requests.
- `isQuestion` is `true` when the idea starts with a question word in English or in the selected language. Question words and prepositions are localized for English, Spanish, Portuguese, French, German and Italian.
- `wordCount` of 4 or more usually means long-tail.
- An idea is unique per country, language and source. The same phrase from YouTube and from Google Search is saved once for each source, because it is a different signal.

## Step 2: from seeds to a CSV

The full script is [`python/autocomplete_keyword_ideas.py`](../python/autocomplete_keyword_ideas.py) in the examples repository. It reads seeds from the arguments or a file, prints the maximum possible cost before it starts, sorts the ideas and writes them to CSV:

```bash
export APIFY_TOKEN=your_token
python python/autocomplete_keyword_ideas.py "heat pump" --questions-out questions.csv
python python/autocomplete_keyword_ideas.py --file seeds.txt --sources web youtube --out ideas.csv
```

The ideas are sorted by seed, country, source, depth and then `position`, so the top suggestion of every modifier comes first, then the second ones, and so on. The first rows of the file are the phrases Google shows most prominently.

The default modifiers are letters and questions (about 38 requests per keyword, country and source). With letters only, the Actor's documentation measured 250 to 400 unique ideas per keyword; with letters, numbers, questions and prepositions, 500 to 750. Niche keywords return fewer.

## Step 3: other countries, YouTube and Shopping

The same seed returns different ideas by country, language and source:

```bash
# Spanish-speaking markets, Google Search and YouTube
python python/autocomplete_keyword_ideas.py "aire acondicionado" --country CO --country MX --country ES \
    --language es --sources web youtube --questions-out preguntas.csv

# Product modifiers and brands from Google Shopping
python python/autocomplete_keyword_ideas.py "mini split" --sources shopping --custom "price" "for" "best {keyword} for"
```

- YouTube ideas show what people want to watch, which helps with video titles.
- Shopping ideas show product modifiers, brands and buying intent for product pages and ad campaigns.
- `--custom` adds your own words after the keyword; `{keyword}` places the keyword yourself.

## Step 4: go deeper with depth 2

With `--depth 2`, each depth-1 idea is sent back to Google to find longer phrases. Depth-2 rows carry the idea they came from in `parentKeyword`, which gives you a simple topic tree. Depth 2 sends many more requests, so set a limit:

```bash
python python/autocomplete_keyword_ideas.py "heat pump" --depth 2 --max-per-keyword 1500
```

## Cost

At the time of writing: USD 0.000025 per unique keyword idea (USD 0.025 per 1,000), with no start fee. Duplicates, the seed keyword itself, failed requests and requests with no suggestions are not charged. Examples from the Actor's documentation:

| Scenario | Ideas | Approximate cost |
|---|---|---|
| 1 keyword, suggestions only | about 15 | USD 0.0004 |
| 1 keyword, A-Z | about 370 | USD 0.009 |
| 10 keywords, A-Z + questions + prepositions | about 6,000 | USD 0.15 |
| 1 keyword, depth 2, capped at 1,500 | 1,500 | USD 0.04 |

The maximum per run is `keywords × countries × sources × maxSuggestionsPerKeyword × 0.000025`, which the script prints before it starts. Check the Actor page for current pricing.

## Next step: add search volume

Autocomplete has no search volume. To decide which ideas are worth a page, send the CSV column `suggestion` to the [Keyword Search Volume and CPC API](https://apify.com/ocius-data/keyword-metrics) in one run (see the [tutorial](keyword-search-volume-cpc-api-python.md)), and check seasonality with the [Google Trends API](https://apify.com/ocius-data/google-trends-reliable).

## Limits worth knowing

- Google returns up to 15 suggestions per request. More ideas come from more modifiers or depth 2, not from one request.
- Suggestions change by the hour and can include city names near the IP that sent the request. The country (`gl`) and language (`hl`) drive the results.
- Google filters some suggestions (for example adult or sensitive terms), so they never appear.

**Try it:** [Google Autocomplete API: Keyword Ideas and Questions on Apify](https://apify.com/ocius-data/google-autocomplete-keyword-ideas). The script used here is in the [examples repository](https://github.com/christianbarbosapayan-commits/apify-data-apis-examples). Feature requests are welcome in the Actor's Issues tab.
