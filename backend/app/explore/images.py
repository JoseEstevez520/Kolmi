"""Openly licensed images for Explore, from Wikimedia Commons (no API key).

Used only when the tool-backed research pass found no image source. The result carries the
image's page URL, the direct https image URL, and the attribution (artist and licence) that the
UI shows under the picture. Search runs alongside the view so it never delays the first content.
"""

from __future__ import annotations

import logging
import re
from typing import Any

import httpx

from ..config import get_settings
from .sanitize import strip_html

log = logging.getLogger(__name__)

COMMONS_API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "KolmiExplore/1.0 (https://github.com/JoseEstevez520/kolmi)"
PHOTO_EXT = re.compile(r"\.(?:jpe?g|webp|png)(?:/|\?|$)", re.I)


def _clean(value: Any, limit: int) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(strip_html(value).split())[:limit]


def _is_photo(url: str) -> bool:
    return url.startswith("https://") and bool(PHOTO_EXT.search(url))


def search(
    query: str,
    *,
    client: httpx.Client | None = None,
    limit: int = 10,
    exclude: frozenset[str] | set[str] = frozenset(),
) -> dict[str, Any] | None:
    """One openly licensed photo for `query` from Wikimedia Commons, with attribution. Images in
    `exclude` are passed over: the session has already shown them."""
    settings = get_settings()
    if not settings.explore_open_images:
        return None
    q = " ".join(str(query or "").split())[:160]
    if not q:
        return None
    params = {
        "action": "query",
        "format": "json",
        "formatversion": "2",
        "generator": "search",
        "gsrnamespace": "6",
        "gsrsearch": f"{q} filetype:bitmap",
        "gsrlimit": str(max(1, min(int(limit), 10))),
        "prop": "imageinfo",
        "iiprop": "url|extmetadata",
        "iiurlwidth": "1280",
        "iiextmetadatafilter": "Artist|LicenseShortName|ImageDescription",
    }
    own = client is None
    if client is None:
        client = httpx.Client(
            timeout=float(settings.explore_open_images_timeout),
            headers={"User-Agent": USER_AGENT},
        )
    try:
        response = client.get(COMMONS_API, params=params, headers={"User-Agent": USER_AGENT})
        if response.status_code >= 400:
            return None
        body = response.json()
    except Exception as exc:  # a missing image never breaks a view
        log.info("explore Wikimedia image lookup failed: %s", exc)
        return None
    finally:
        if own:
            client.close()
    pages = (body.get("query") or {}).get("pages") if isinstance(body, dict) else None
    if not isinstance(pages, list):
        return None
    ordered = sorted(
        (page for page in pages if isinstance(page, dict)),
        key=lambda page: page.get("index") if isinstance(page.get("index"), int) else 999,
    )
    for page in ordered:
        info_list = page.get("imageinfo")
        info = info_list[0] if isinstance(info_list, list) and info_list else None
        if not isinstance(info, dict):
            continue
        thumb = str(info.get("thumburl") or "").strip()
        landing = str(info.get("descriptionurl") or "").strip()
        if not _is_photo(thumb) or not landing.startswith("https://") or thumb in exclude:
            continue
        meta = info.get("extmetadata") if isinstance(info.get("extmetadata"), dict) else {}
        artist = _clean((meta.get("Artist") or {}).get("value") if isinstance(meta.get("Artist"), dict) else "", 90)
        license_name = _clean(
            (meta.get("LicenseShortName") or {}).get("value")
            if isinstance(meta.get("LicenseShortName"), dict)
            else "",
            60,
        )
        description = _clean(
            (meta.get("ImageDescription") or {}).get("value")
            if isinstance(meta.get("ImageDescription"), dict)
            else "",
            200,
        )
        title = _clean(str(page.get("title") or "").removeprefix("File:"), 160)
        if not title:
            title = q
        credit = " · ".join(part for part in (artist, license_name or "Wikimedia Commons") if part)
        return {
            "title": title,
            "url": landing,
            "kind": "image",
            "via": "wikimedia/commons",
            "provider": "wikimedia",
            "image": thumb,
            "snippet": description,
            "credit": credit,
        }
    return None
