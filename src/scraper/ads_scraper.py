"""Playwright scraper for a single advertiser's Meta Ads Library page.

Responsibilities:
  - load the advertiser page and scroll until all ad cards are loaded
  - extract per-ad metadata (archive id, status, start date, ad copy)
  - capture the mp4 URL for a single ad on demand (used for top-N download)
The DOM of Ads Library changes often; extraction is text-pattern based so it
degrades gracefully rather than depending on brittle CSS class names.
"""
import re
from typing import Optional

from playwright.sync_api import Page, TimeoutError as PWTimeout

from src.config.settings import Settings

_LIB_ID = re.compile(r"Library ID[:\s]+(\d+)", re.I)
# matches "16 Jun 2026" and "Jun 16, 2026"
_START = re.compile(
    r"Started running on\s+"
    r"(\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4}|[A-Za-z]{3,9}\s+\d{1,2},?\s+\d{4})",
    re.I,
)
_STATUS = re.compile(r"\b(Active|Inactive)\b", re.I)


def _extract_cards(page: Page) -> list[dict]:
    """Return text of every ad card holding BOTH a Library ID and a start date.

    Picks the *tightest* container per ad so the date and copy stay together
    but page chrome is excluded.
    """
    blocks = page.evaluate(
        """() => {
            const out = [];
            for (const n of document.querySelectorAll('div')) {
                const t = n.innerText || '';
                if ((t.match(/Library ID/g) || []).length === 1
                    && t.includes('Started running on')) {
                    out.push(t);
                }
            }
            return out;
        }"""
    )
    # group every candidate block by archive id; different blocks carry
    # different pieces (header has the date, the largest has the full copy)
    grouped: dict[str, list[str]] = {}
    for text in blocks:
        m = _LIB_ID.search(text)
        if m:
            grouped.setdefault(m.group(1), []).append(text)

    cards = []
    for archive_id, texts in grouped.items():
        start = next((s for t in texts if (s := _START.search(t))), None)
        status = next((s for t in texts if (s := _STATUS.search(t))), None)
        copy_block = max(texts, key=len)  # most complete copy
        cards.append(
            {
                "archive_id": archive_id,
                "status": status.group(1).title() if status else "Unknown",
                "start_date_raw": start.group(1).strip() if start else None,
                "ad_text": _clean_copy(copy_block),
            }
        )
    return cards


def _clean_copy(text: str) -> str:
    """Strip the boilerplate lines, keep the human-written ad copy."""
    drop = ("Library ID", "Started running on", "Sponsored", "Active", "Inactive",
            "See ad details", "See summary details", "This ad has")
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    kept = [l for l in lines if not any(l.startswith(d) for d in drop)]
    return " ".join(kept).strip()


def scrape_ads(page: Page, settings: Settings) -> list[dict]:
    """Load the advertiser page, scroll to the end, return all ad cards."""
    page.goto(settings.library_url(), wait_until="domcontentloaded", timeout=60_000)
    _dismiss_cookie_banner(page)
    try:
        page.wait_for_selector("text=Library ID", timeout=30_000)
    except PWTimeout:
        return []

    prev_height, stale = 0, 0
    for _ in range(settings.max_scroll):
        page.mouse.wheel(0, 4000)
        page.wait_for_timeout(1500)
        height = page.evaluate("document.body.scrollHeight")
        if height == prev_height:
            stale += 1
            if stale >= 3:  # height unchanged 3x => fully loaded
                break
        else:
            stale = 0
        prev_height = height
    return _extract_cards(page)


def capture_video_url(page: Page, settings: Settings, archive_id: str) -> Optional[str]:
    """Open a single ad and sniff its mp4 URL off the network."""
    found: list[str] = []

    def on_response(resp):
        url = resp.url
        if ".mp4" in url and "video" in (resp.headers.get("content-type", "") + url):
            found.append(url)

    page.on("response", on_response)
    try:
        page.goto(settings.single_ad_url(archive_id),
                  wait_until="domcontentloaded", timeout=60_000)
        _dismiss_cookie_banner(page)
        # nudge autoplay and give the network a moment
        for _ in range(6):
            page.wait_for_timeout(1000)
            if found:
                break
    finally:
        page.remove_listener("response", on_response)
    return found[0] if found else None


def _dismiss_cookie_banner(page: Page) -> None:
    for label in ("Allow all cookies", "Decline optional cookies", "Only allow essential cookies"):
        try:
            page.click(f"text={label}", timeout=2500)
            return
        except PWTimeout:
            continue
