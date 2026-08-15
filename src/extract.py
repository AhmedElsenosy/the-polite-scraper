"""
Stage 2 — Find all three pages.
Stage 3 — Extract the raw records.

Turns saved HTML into (a) lists of URLs and (b) raw, untouched-text book
records. No cleaning or type conversion happens here — that is Stage 4's job
in normalize.py. This module only answers "which parts of the page do I need?".
"""

from datetime import datetime, timezone
from urllib.parse import urljoin

from bs4 import BeautifulSoup


def _soup(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "lxml")


def extract_book_links(html: str, page_url: str) -> list[str]:
    """Every book link on a catalogue page, turned into absolute URLs."""
    soup = _soup(html)
    links: list[str] = []
    for article in soup.select("article.product_pod"):
        a_tag = article.select_one("h3 a")
        if a_tag and a_tag.get("href"):
            links.append(urljoin(page_url, a_tag["href"]))
    return links


def extract_next_page_url(html: str, page_url: str) -> str | None:
    """The catalogue's own 'next' link, or None on the last page."""
    soup = _soup(html)
    next_link = soup.select_one("li.next a")
    if next_link and next_link.get("href"):
        return urljoin(page_url, next_link["href"])
    return None


def extract_book_detail(html: str, product_url: str, source_page: str) -> dict:
    """The eight raw fields for one book detail page. Missing values become None
    — never invent text that was not on the page."""
    soup = _soup(html)
    main = soup.select_one("div.product_main")

    title = None
    price_text = None
    availability_text = None
    rating_text = None

    if main:
        title_tag = main.select_one("h1")
        if title_tag:
            title = title_tag.get_text(strip=True)

        price_tag = main.select_one("p.price_color")
        if price_tag:
            price_text = price_tag.get_text(strip=True)

        avail_tag = main.select_one("p.instock.availability")
        if avail_tag:
            # the tag's text has stray whitespace/newlines around the number
            availability_text = " ".join(avail_tag.get_text(strip=True).split())

        rating_tag = main.select_one("p.star-rating")
        if rating_tag:
            classes = rating_tag.get("class", [])
            rating_text = next((c for c in classes if c != "star-rating"), None)

    description = None
    desc_heading = soup.select_one("div#product_description")
    if desc_heading:
        desc_paragraph = desc_heading.find_next_sibling("p")
        if desc_paragraph:
            description = desc_paragraph.get_text(strip=True)

    return {
        "title": title,
        "product_url": product_url,
        "price_text": price_text,
        "availability_text": availability_text,
        "rating_text": rating_text,
        "description": description,
        "source_page": source_page,
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
