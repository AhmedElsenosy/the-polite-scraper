# The Polite Scraper — Books to Scrape

FlyRank Internship · Backend Track · Week 5 · Assignment A9.
A small pipeline that downloads the first 3 catalogue pages of Books to Scrape,
visits all 60 book pages, and turns the HTML into clean, schema-checked JSON —
without crashing on a broken page, and with an honest report at the end.

## Target classification (Stage 0)

- **Site:** https://books.toscrape.com
- **Why this is OK to scrape:** Books to Scrape is a public sandbox built for
  people to practise scraping on — its own homepage says "We love being
  scraped!". That is the permission this assignment relies on.
- **Scope:** only the first 3 catalogue pages (`/catalogue/page-1.html`
  through `page-3.html`) and the ~60 book detail pages linked from them.
  Nothing else on the site is touched.
- **robots.txt result:** requesting `https://books.toscrape.com/robots.txt`
  returns **HTTP 404 — no robots file found**. A missing file is not
  permission by itself, but combined with the site's stated purpose as a
  scraping sandbox, proceeding here is appropriate.
- **Data collected:** book title, price, availability, star rating,
  description, and the page each record came from — all publicly rendered
  in the page's own HTML, nothing behind a login.

> I will not reuse this code on another site without checking its rules and terms first.

## Lane

Python 3.10+ — `requests` for HTTP, `BeautifulSoup` (`lxml` parser) for HTML,
`Pydantic` for schema validation.

## Project layout

```
scraper/
├── src/
│   ├── config.py      # constants: URLs, user-agent, timeout, delay, retry rules
│   ├── fetch.py        # Stage 1 & 5: polite fetching, caching, retry
│   ├── extract.py       # Stage 2 & 3: HTML -> links / raw records
│   ├── normalize.py     # Stage 4: raw text -> clean typed values
│   ├── schema.py         # Stage 4: the Pydantic record schema
│   ├── report.py          # Stage 4/6: write books.json / errors.json / run-report.json
│   └── main.py             # orchestrates all stages, CLI entry point
├── requirements.txt
├── .gitignore
└── README.md
```

## How to run

```bash
cd scraper
python -m venv .venv && source .venv/bin/activate   # optional but recommended
pip install -r requirements.txt
python -m src.main
```

To prove the pipeline survives a broken page on purpose (Stage 5 checkpoint):

```bash
python -m src.main --test-failure
```

Outputs:
- `output/books.json` — validated records
- `output/errors.json` — records that failed schema validation, with a reason
- `output/run-report.json` — counts and timing for the run
- `cache/` — every fetched page, saved once and reused on later runs (not committed)

## Record schema

| Field | Type | Notes |
|---|---|---|
| `title` | string | required |
| `product_url` | string | required, absolute `https://` URL — the record's canonical identity |
| `price_gbp` | float | required, parsed from `price_text` |
| `price_text` | string | required, original text kept for reference (e.g. `"£51.77"`) |
| `availability_text` | string | required, original text (e.g. `"In stock (22 available)"`) |
| `in_stock` | bool | derived from `availability_text` |
| `stock_count` | int or null | derived from `availability_text`, null if not parseable |
| `rating` | int (1–5) | required, mapped from the word rating |
| `rating_text` | string | required, original word (e.g. `"Three"`) |
| `description` | string or null | null when the book page has no description |
| `source_page` | string | required, the catalogue page this book link was found on |
| `fetched_at` | string | required, ISO-8601 UTC timestamp of the fetch |

## Politeness rules

- Identifying `User-Agent`: `FlyRankInternshipA9/1.0 (+https://github.com/AhmedElsenosy/the-polite-scraper)`
- 10-second timeout on every request
- At least 500 ms delay between real (non-cached) requests
- Every response's status code is checked before anything else happens
- Every page is cached after its first successful fetch; reruns read from
  `cache/` and only touch the live site for pages not yet cached
- One retry (after a short pause) on timeouts and 5xx errors; 404 and 403
  are never retried

## Why no browser was needed

All the data this assignment needs — title, price, availability, rating,
description — is already present in the HTML the server sends back on the
very first request. Loading the page in a browser and running its
JavaScript would add cost (a much heavier request, slower run) without
unlocking any data that wasn't already there.

## Known limitation

Some book descriptions on the sandbox itself contain a duplicated paragraph
before the "...more" marker (e.g. "A Light in the Attic") — this is present
in the site's own HTML, not something the scraper introduces. The scraper
stores exactly what's on the page rather than guessing at a cleanup rule
that wasn't part of the spec. Separately, `stock_count` is null whenever
`availability_text` doesn't match the "(N available)" pattern — that only
empties one field, it never fails the whole record.

## Sample run report

```json
{
  "start_time": "2026-08-15T19:35:01+00:00",
  "end_time": "2026-08-15T19:36:26+00:00",
  "duration_seconds": 84.64,
  "catalogue_pages_visited": 3,
  "unique_book_urls_discovered": 60,
  "detail_pages_attempted": 60,
  "cache_hits": 0,
  "live_fetches": 63,
  "valid_records": 60,
  "invalid_records": 0,
  "failed_pages": 0,
  "failed_pages_detail": []
}
```

## Ethics note

This scraper only targets a site that explicitly invites scraping, and only
collects data already public in the page's own HTML — nothing behind a
login or paywall. If a site offers an official API, that should be used
instead of scraping HTML. The scraper collects only the fields this
project needs, not entire pages, and never tries to bypass a block or
rate limit — a 403 means stop, not retry harder.
