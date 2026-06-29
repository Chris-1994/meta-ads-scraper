"""Deterministic longevity-weighted ranking of scraped ads.

No performance metrics are public, so we rank on proxies:
  - days_running: how long the ad has been live (oldest still-running = proven)
  - variant_count: how many near-identical creatives the advertiser runs
  - recency: small tie-breaker bonus
Variants of one creative are grouped; each group is represented by one row.
"""
import re
from datetime import date

from dateutil import parser as dateparser

from src.config.settings import RankWeights


def _parse_start(raw: str | None) -> date | None:
    if not raw:
        return None
    try:
        return dateparser.parse(raw, fuzzy=True).date()
    except (ValueError, OverflowError):
        return None


def _norm(text: str) -> str:
    """Normalize ad copy so trivial differences group together."""
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", "", (text or "").lower())).strip()[:200]


def rank(ads: list[dict], weights: RankWeights, today: date | None = None) -> list[dict]:
    today = today or date.today()

    # group by normalized copy to count variants
    groups: dict[str, list[dict]] = {}
    for ad in ads:
        groups.setdefault(_norm(ad.get("ad_text", "")) or ad["archive_id"], []).append(ad)

    ranked: list[dict] = []
    for members in groups.values():
        # representative = the longest-running member of the group
        dated = []
        for m in members:
            start = _parse_start(m.get("start_date_raw"))
            days = (today - start).days if start else 0
            dated.append((days, start, m))
        dated.sort(key=lambda x: x[0], reverse=True)
        days, start, rep = dated[0]

        variant_count = len(members)
        recency = max(0, 30 - (today - (start or today)).days) if start else 0
        score = (days * weights.longevity
                 + variant_count * weights.variants
                 + recency * weights.recency)

        ranked.append({
            **rep,
            "start_date": start.isoformat() if start else None,
            "days_running": days,
            "variant_count": variant_count,
            "score": round(score, 2),
        })

    ranked.sort(key=lambda a: a["score"], reverse=True)
    for i, a in enumerate(ranked, 1):
        a["rank"] = i
    return ranked
