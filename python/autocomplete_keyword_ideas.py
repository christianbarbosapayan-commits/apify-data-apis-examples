"""Long-tail keyword ideas and questions from Google Autocomplete, saved to CSV.

For each seed keyword the Actor asks Google Search, YouTube or Google Shopping
for its autocomplete suggestions, expanded with letters, numbers, question words
and prepositions ("alphabet soup"). This script writes every unique idea to a
CSV file and, optionally, the questions alone to a second file for FAQ sections
and content briefs.

Usage:
    export APIFY_TOKEN=your_token
    python python/autocomplete_keyword_ideas.py "heat pump"
    python python/autocomplete_keyword_ideas.py "aire acondicionado" --country CO --country MX --language es --questions-out preguntas.csv
    python python/autocomplete_keyword_ideas.py --file seeds.txt --sources web youtube --depth 2 --max-per-keyword 1500

Each unique idea saved is one billable event. Duplicates, the seed itself and
failed requests are not charged. The script prints the maximum possible cost
before it starts and passes a cost cap to the run. Check the Actor page for
current pricing.
"""

import argparse
import csv
import os
import sys
from decimal import Decimal

from apify_client import ApifyClient

ACTOR = "ocius-data/google-autocomplete-keyword-ideas"
PRICE_PER_IDEA = Decimal("0.000025")  # keyword-idea event, from the Actor's README (November 2026)
COLUMNS = [
    "seed", "suggestion", "source", "country", "language", "modifier", "modifierType",
    "depth", "position", "relevance", "wordCount", "isQuestion", "parentKeyword", "searchUrl",
]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("keywords", nargs="*", help="Seed keywords")
    parser.add_argument("--file", default="", help="Text file with one seed keyword per line")
    parser.add_argument("--sources", nargs="+", default=["web"], choices=["web", "youtube", "shopping"])
    parser.add_argument("--modifiers", nargs="*", default=["letters", "questions"],
                        choices=["letters", "numbers", "questions", "prepositions"],
                        help="Expansion modifiers. Pass --modifiers with no value for the seed suggestions only.")
    parser.add_argument("--custom", nargs="*", default=[], help='Custom modifiers, for example "price" "near me" "best {keyword} for"')
    parser.add_argument("--country", action="append", help="Two-letter country code. Repeat for several countries (default US).")
    parser.add_argument("--language", default="en", help="Language code, for example en, es, pt or en-GB")
    parser.add_argument("--depth", type=int, default=1, choices=[1, 2], help="2 also expands each depth-1 idea")
    parser.add_argument("--max-per-keyword", type=int, default=500, help="Maximum ideas per keyword, country and source")
    parser.add_argument("--out", default="keyword_ideas.csv", help="CSV file with every idea")
    parser.add_argument("--questions-out", default="", help="Optional CSV file with the questions only")
    parser.add_argument("--max-cost", default="0.50", help="Maximum cost of the run in USD")
    args = parser.parse_args()

    keywords = list(args.keywords)
    if args.file:
        with open(args.file, encoding="utf-8") as f:
            keywords += [line.strip() for line in f if line.strip()]
    if not keywords:
        parser.error("Give at least one keyword or --file")
    countries = args.country or ["US"]

    worst_case = len(keywords) * len(countries) * len(args.sources) * args.max_per_keyword * PRICE_PER_IDEA
    print(f"Maximum possible cost: USD {worst_case:.4f} (cap for this run: USD {args.max_cost})")

    client = ApifyClient(os.environ["APIFY_TOKEN"])
    run_input = {
        "keywords": keywords,
        "sources": args.sources,
        "modifiers": args.modifiers,
        "customModifiers": args.custom,
        "depth": args.depth,
        "countries": countries,
        "language": args.language,
        "maxSuggestionsPerKeyword": args.max_per_keyword,
    }
    run = client.actor(ACTOR).call(run_input=run_input, max_total_charge_usd=Decimal(args.max_cost))
    if run is None or run.status != "SUCCEEDED":
        sys.exit(f"Run finished with status {run.status if run else 'unknown'}: https://console.apify.com/view/runs/{run.id if run else ''}")

    ideas = list(client.dataset(run.default_dataset_id).iterate_items())
    if not ideas:
        sys.exit("No ideas were returned. Check the RUN_SUMMARY record of the run in Apify Console.")
    # Position is the place in Google's list for one request. Sorting by it puts the
    # top suggestion of every modifier first, then the second ones, and so on.
    ideas.sort(key=lambda r: (r["seed"], r["country"], r["source"], r["depth"], r["position"]))

    with open(args.out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(ideas)

    questions = [r for r in ideas if r.get("isQuestion")]
    if args.questions_out:
        with open(args.questions_out, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(questions)

    long_tail = sum(1 for r in ideas if r["wordCount"] >= 4)
    print(f"{len(ideas)} unique ideas for {len(keywords)} keyword(s): {len(questions)} questions, "
          f"{long_tail} long-tail (4 words or more). Approximate cost: USD {len(ideas) * PRICE_PER_IDEA:.4f}")
    for source in args.sources:
        count = sum(1 for r in ideas if r["source"] == source)
        print(f"  {source}: {count}")
    if questions:
        print("Sample questions:")
        for r in questions[:10]:
            print(f"  - {r['suggestion']} ({r['country']}, {r['source']})")
    print(f"All ideas saved to {args.out}" + (f", questions to {args.questions_out}" if args.questions_out else ""))


if __name__ == "__main__":
    main()
