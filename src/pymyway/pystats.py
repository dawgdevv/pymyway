"""Fetch live package metadata + download stats from PyPI.

Uses only the standard library so no new dependency is added.

Two endpoints are consulted per package:
  * https://pypi.org/pypi/<pkg>/json            -> version, last upload, summary, links
  * https://pypistats.org/api/packages/<pkg>/recent -> last month / week / day downloads

pypistats.org rate-limits bursty callers (HTTP 429), so requests are spaced
and one retry with backoff is attempted before degrading to "downloads: n/a".

Results are cached per-process to avoid refetching when a user re-selects the
same package. No telemetry is sent anywhere by this module — these are public
read-only APIs.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from functools import lru_cache

_PYPI = "https://pypi.org/pypi/{pkg}/json"
_STATS = "https://pypistats.org/api/packages/{pkg}/recent"
_UA = "pymyway/0.1 (https://github.com/dawgdevv/pymyway)"
_SPACING_S = 3.0  # minimum seconds between pypistats calls
_LAST_STATS_CALL = 0.0


@dataclass(frozen=True)
class PackageInfo:
    name: str
    version: str
    last_upload: str            # ISO date or "unknown"
    summary: str
    homepage: str
    author: str
    downloads_month: int | None  # None when stats unavailable (rate-limited)


def _get_json(url: str, timeout: int = 10) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": _UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _fetch_pypi(pkg: str) -> dict:
    data = _get_json(_PYPI.format(pkg=pkg))
    info = data["info"]
    version = info["version"]
    releases = data.get("releases", {}) or {}
    files = releases.get(version) or []
    upload = files[0]["upload_time"] if files else "unknown"
    urls = info.get("project_urls") or {}
    homepage = (
        info.get("home_page")
        or urls.get("Homepage")
        or urls.get("Documentation")
        or ""
    )
    return {
        "version": version,
        "last_upload": upload,
        "summary": info.get("summary") or "",
        "homepage": homepage,
        "author": info.get("author") or "",
    }


def _fetch_stats(pkg: str) -> int | None:
    """Return last-month downloads, or None if unavailable.

    Honors a coarse rate limit by spacing calls and retrying once on 429.
    """
    global _LAST_STATS_CALL
    wait = _SPACING_S - (time.monotonic() - _LAST_STATS_CALL)
    if wait > 0:
        time.sleep(wait)
    url = _STATS.format(pkg=pkg)
    for _ in range(2):
        try:
            _LAST_STATS_CALL = time.monotonic()
            data = _get_json(url)
            return int(data["data"]["last_month"])
        except (urllib.error.HTTPError, urllib.error.URLError, KeyError, ValueError):
            time.sleep(_SPACING_S)
    return None


@lru_cache(maxsize=128)
def fetch_package_info(pkg: str) -> PackageInfo:
    """Return live metadata + download stats for a PyPI package.

    Pure-ish: hits the network, caches the result. Safe to call repeatedly.
    """
    pkg = pkg.lower().strip()
    try:
        meta = _fetch_pypi(pkg)
    except (urllib.error.HTTPError, urllib.error.URLError, KeyError, ValueError):
        return PackageInfo(
            name=pkg, version="?", last_upload="unknown", summary="",
            homepage="", author="", downloads_month=None,
        )
    downloads = _fetch_stats(pkg)
    return PackageInfo(
        name=pkg,
        version=meta["version"],
        last_upload=meta["last_upload"],
        summary=meta["summary"],
        homepage=meta["homepage"],
        author=meta["author"],
        downloads_month=downloads,
    )


def human_downloads(n: int | None) -> str:
    if n is None:
        return "n/a"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M/mo"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K/mo"
    return f"{n}/mo"
