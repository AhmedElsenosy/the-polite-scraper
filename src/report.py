"""
Stage 4 (store) & Stage 5/6 (report) — turn in-memory results into the three
JSON files a stranger can inspect: books.json, errors.json, run-report.json.
"""

import json
import os

from . import config


def _write_json(data, path: str) -> str:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return path


def save_books(records: list[dict], path: str | None = None) -> str:
    path = path or os.path.join(config.OUTPUT_DIR, "books.json")
    return _write_json(records, path)


def save_errors(errors: list[dict], path: str | None = None) -> str:
    path = path or os.path.join(config.OUTPUT_DIR, "errors.json")
    return _write_json(errors, path)


def save_run_report(stats: dict, path: str | None = None) -> str:
    path = path or os.path.join(config.OUTPUT_DIR, "run-report.json")
    return _write_json(stats, path)
