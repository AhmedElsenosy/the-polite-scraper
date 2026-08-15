"""
Central place for every constant the scraper uses.
Change values here, not inside the other modules.
"""

BASE_URL = "https://books.toscrape.com"
START_URL = f"{BASE_URL}/catalogue/page-1.html"

# A polite robot names itself. Put your real repo link here before you publish.
USER_AGENT = "FlyRankInternshipA9/1.0 (+https://github.com/AhmedElsenosy/the-polite-scraper)"

TIMEOUT_SECONDS = 10          # give up after this many seconds, never wait forever
DELAY_SECONDS = 0.5           # politeness pause between real (non-cached) requests
MAX_CATALOGUE_PAGES = 3       # Stage 2: only the first 3 catalogue pages

MAX_ATTEMPTS = 2              # 1 try + 1 retry — only for timeouts and 5xx errors
RETRY_DELAY_SECONDS = 2       # pause before that one retry

CACHE_DIR = "cache"
OUTPUT_DIR = "output"
