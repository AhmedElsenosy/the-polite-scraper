"""
Stage 4 — Clean it, check it, store it.

Raw strings are ingredients; this module is the recipe. It turns the eight raw
text fields from extract.py into clean typed values, then validates the result
against the BookRecord schema.
"""

import re

from pydantic import ValidationError

from .schema import BookRecord

RATING_WORDS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}

_PRICE_RE = re.compile(r"[\d.]+")
_STOCK_COUNT_RE = re.compile(r"\((\d+)\s+available\)")


def parse_price_gbp(price_text: str | None) -> float | None:
    """'£51.77' -> 51.77"""
    if not price_text:
        return None
    match = _PRICE_RE.search(price_text)
    return float(match.group()) if match else None


def parse_rating(rating_text: str | None) -> int | None:
    """'Three' -> 3"""
    if not rating_text:
        return None
    return RATING_WORDS.get(rating_text)


def parse_availability(availability_text: str | None) -> tuple[bool, int | None]:
    """'In stock (22 available)' -> (True, 22)"""
    if not availability_text:
        return False, None
    in_stock = "in stock" in availability_text.lower()
    match = _STOCK_COUNT_RE.search(availability_text)
    stock_count = int(match.group(1)) if match else None
    return in_stock, stock_count


def normalize_record(raw: dict) -> dict:
    """Raw extracted dict -> the shape the schema expects.
    Keeps every original text field alongside its derived clean value."""
    in_stock, stock_count = parse_availability(raw.get("availability_text"))

    return {
        "title": raw.get("title"),
        "product_url": raw.get("product_url"),
        "price_gbp": parse_price_gbp(raw.get("price_text")),
        "price_text": raw.get("price_text"),
        "availability_text": raw.get("availability_text"),
        "in_stock": in_stock,
        "stock_count": stock_count,
        "rating": parse_rating(raw.get("rating_text")),
        "rating_text": raw.get("rating_text"),
        "description": raw.get("description"),
        "source_page": raw.get("source_page"),
        "fetched_at": raw.get("fetched_at"),
    }


def validate_record(raw: dict) -> tuple[BookRecord | None, str | None]:
    """Normalize + validate one raw record.
    Returns (BookRecord, None) on success, or (None, error_reason) on failure."""
    normalized = normalize_record(raw)
    try:
        record = BookRecord(**normalized)
        return record, None
    except ValidationError as exc:
        return None, str(exc)
