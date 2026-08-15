"""
Stage 1 — Fetch once, cache once.
Stage 5 — One bad page must not kill the run.

Everything network-related lives here: the user-agent, the timeout, the status
check, the cache, the politeness delay, and the retry rule (retry timeouts and
5xx errors once; never retry 404 or 403).
"""

import os
import time
from dataclasses import dataclass
from urllib.parse import urlparse

import requests

from . import config


@dataclass
class FetchResult:
    """What every fetch attempt returns, success or failure."""

    url: str
    success: bool
    html: str | None = None
    status_code: int | None = None
    from_cache: bool = False
    # one of: "not_found", "forbidden", "server_error", "timeout", "connection_error"
    error: str | None = None


def _cache_filename(url: str) -> str:
    """Turn a URL into a readable, deterministic cache file name.

    https://books.toscrape.com/catalogue/page-1.html -> catalogue-page-1.html
    """
    path = urlparse(url).path.strip("/") or "index"
    safe = path.replace("/", "-")
    if not safe.endswith(".html"):
        safe += ".html"
    return safe


def _cache_path(url: str) -> str:
    return os.path.join(config.CACHE_DIR, _cache_filename(url))


def fetch_page(url: str, use_cache: bool = True) -> FetchResult:
    """Fetch one page, politely. Reads from cache when available."""
    os.makedirs(config.CACHE_DIR, exist_ok=True)
    cache_path = _cache_path(url)

    if use_cache and os.path.exists(cache_path):
        with open(cache_path, "r", encoding="utf-8") as f:
            html = f.read()
        print(f"CACHE HIT  {url}  ({len(html)} bytes)")
        return FetchResult(url=url, success=True, html=html, status_code=200, from_cache=True)

    return _fetch_with_retry(url, cache_path)


def _fetch_with_retry(url: str, cache_path: str, attempt: int = 1) -> FetchResult:
    headers = {"User-Agent": config.USER_AGENT}

    try:
        response = requests.get(url, headers=headers, timeout=config.TIMEOUT_SECONDS)
        # books.toscrape.com sends UTF-8 bytes but omits "charset=utf-8" in the
        # Content-Type header, so requests falls back to ISO-8859-1 and mangles
        # £, curly quotes, and accented characters ("£" -> "Â£"). Force it.
        response.encoding = "utf-8"
    except requests.exceptions.Timeout:
        if attempt < config.MAX_ATTEMPTS:
            time.sleep(config.RETRY_DELAY_SECONDS)
            return _fetch_with_retry(url, cache_path, attempt + 1)
        return FetchResult(url=url, success=False, error="timeout")
    except requests.exceptions.RequestException as exc:
        return FetchResult(url=url, success=False, error=f"connection_error: {exc}")

    status = response.status_code

    if status == 200:
        with open(cache_path, "w", encoding="utf-8") as f:
            f.write(response.text)
        print(f"FETCH      {url}  ({len(response.text)} bytes)")
        time.sleep(config.DELAY_SECONDS)  # only on a real request — cache hits skip this
        return FetchResult(url=url, success=True, html=response.text, status_code=200, from_cache=False)

    if status == 404:
        # the page does not exist — asking again will not create it
        return FetchResult(url=url, success=False, status_code=404, error="not_found")

    if status == 403:
        # the site said no — asking again is how a polite robot becomes a pest
        return FetchResult(url=url, success=False, status_code=403, error="forbidden")

    if status >= 500 and attempt < config.MAX_ATTEMPTS:
        time.sleep(config.RETRY_DELAY_SECONDS)
        return _fetch_with_retry(url, cache_path, attempt + 1)

    return FetchResult(url=url, success=False, status_code=status, error="server_error")
