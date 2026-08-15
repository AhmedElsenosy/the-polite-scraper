"""
Entry point. Runs the whole pipeline: fetch -> extract -> normalize -> validate
-> store -> report. Run with:

    python -m src.main
    python -m src.main --test-failure   # injects one broken URL on purpose (Stage 5 checkpoint)
"""

import argparse
import os
from datetime import datetime, timezone

from . import config
from .extract import extract_book_detail, extract_book_links, extract_next_page_url
from .fetch import fetch_page
from .normalize import validate_record
from .report import save_books, save_errors, save_run_report


def discover_book_urls(max_pages: int = config.MAX_CATALOGUE_PAGES):
    """Stage 2: follow the catalogue's own 'next' links, collect unique book URLs.
    Returns {book_url: source_catalogue_page_url}, plus fetch bookkeeping."""
    book_sources: dict[str, str] = {}
    page_url = config.START_URL
    pages_visited = 0
    cache_hits = 0
    live_fetches = 0

    for _ in range(max_pages):
        result = fetch_page(page_url)
        if not result.success:
            print(f"WARNING: could not load catalogue page {page_url}: {result.error}")
            break

        pages_visited += 1
        cache_hits += 1 if result.from_cache else 0
        live_fetches += 0 if result.from_cache else 1

        for link in extract_book_links(result.html, page_url):
            book_sources.setdefault(link, page_url)

        next_url = extract_next_page_url(result.html, page_url)
        if not next_url:
            break
        page_url = next_url

    return book_sources, pages_visited, cache_hits, live_fetches


def scrape_all_books(book_sources: dict[str, str]):
    """Stages 3, 4, 5: fetch each detail page, extract, normalize, validate —
    and keep going even when one page fails."""
    good_records: dict[str, dict] = {}   # keyed by canonical product_url -> idempotent
    errors: list[dict] = []
    failed_pages: list[dict] = []
    cache_hits = 0
    live_fetches = 0

    for url, source_page in book_sources.items():
        result = fetch_page(url)

        if not result.success:
            failed_pages.append({"url": url, "reason": result.error})
            continue

        cache_hits += 1 if result.from_cache else 0
        live_fetches += 0 if result.from_cache else 1

        raw = extract_book_detail(result.html, product_url=url, source_page=source_page)
        record, error_reason = validate_record(raw)

        if record is None:
            errors.append({"product_url": url, "reason": error_reason, "raw": raw})
            continue

        good_records[record.product_url] = record.model_dump()

    return good_records, errors, failed_pages, cache_hits, live_fetches


def run(inject_fake_url: bool = False) -> None:
    os.makedirs(config.CACHE_DIR, exist_ok=True)
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)

    start_time = datetime.now(timezone.utc)
    print(f"=== Polite Scraper run started {start_time.isoformat(timespec='seconds')} ===")

    book_sources, pages_visited, cat_cache_hits, cat_fetches = discover_book_urls()
    print(
        f"catalogue_pages={pages_visited} "
        f"discovered={len(book_sources)} unique_urls={len(book_sources)}"
    )

    if inject_fake_url:
        fake_url = f"{config.BASE_URL}/catalogue/this-book-does-not-exist_00000/index.html"
        book_sources[fake_url] = config.START_URL
        print(f"TEST MODE: injected a broken URL on purpose -> {fake_url}")

    good_records, errors, failed_pages, det_cache_hits, det_fetches = scrape_all_books(book_sources)

    books_path = save_books(list(good_records.values()))
    errors_path = save_errors(errors)

    end_time = datetime.now(timezone.utc)
    stats = {
        "start_time": start_time.isoformat(timespec="seconds"),
        "end_time": end_time.isoformat(timespec="seconds"),
        "duration_seconds": round((end_time - start_time).total_seconds(), 2),
        "catalogue_pages_visited": pages_visited,
        "unique_book_urls_discovered": len(book_sources),
        "detail_pages_attempted": len(book_sources),
        "cache_hits": cat_cache_hits + det_cache_hits,
        "live_fetches": cat_fetches + det_fetches,
        "valid_records": len(good_records),
        "invalid_records": len(errors),
        "failed_pages": len(failed_pages),
        "failed_pages_detail": failed_pages,
    }
    report_path = save_run_report(stats)

    print("=== Run finished ===")
    print(
        f"valid_records={len(good_records)} "
        f"invalid_records={len(errors)} "
        f"failed_pages={len(failed_pages)} "
        f"duration_seconds={stats['duration_seconds']}"
    )
    print(f"-> {books_path}")
    print(f"-> {errors_path}")
    print(f"-> {report_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Polite scraper for books.toscrape.com")
    parser.add_argument(
        "--test-failure",
        action="store_true",
        help="Inject one made-up book URL to prove the run survives a broken page.",
    )
    args = parser.parse_args()
    run(inject_fake_url=args.test_failure)
