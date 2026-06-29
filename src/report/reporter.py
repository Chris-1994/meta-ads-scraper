"""Emit report.json and a human-readable report.md from ranked + transcribed ads."""
import json

from src.config.settings import REPORT_JSON, REPORT_MD


def write_reports(ranked: list[dict], page_id: str) -> None:
    REPORT_JSON.parent.mkdir(parents=True, exist_ok=True)
    REPORT_JSON.write_text(json.dumps({"page_id": page_id, "ads": ranked}, indent=2))
    REPORT_MD.write_text(_render_md(ranked, page_id))


def _render_md(ranked: list[dict], page_id: str) -> str:
    lines = [f"# Meta Ads Library report — page `{page_id}`", "",
             f"Total ranked creatives: **{len(ranked)}**", "",
             "## Ranking (longevity-weighted)", "",
             "| # | Score | Days running | Variants | Started | Library ID |",
             "|--|--|--|--|--|--|"]
    for a in ranked:
        lines.append(
            f"| {a['rank']} | {a['score']} | {a['days_running']} | "
            f"{a['variant_count']} | {a.get('start_date') or '—'} | {a['archive_id']} |"
        )

    transcribed = [a for a in ranked if a.get("transcript")]
    if transcribed:
        best = transcribed[0]
        lines += ["", "## 🏆 Best video (top-ranked with transcript)", "",
                  f"- **Library ID:** {best['archive_id']}",
                  f"- **Running:** {best['days_running']} days ({best['variant_count']} variants)",
                  f"- **Video:** `{best.get('video_path') or '—'}`", "",
                  "**Ad copy:**", "", f"> {best.get('ad_text') or '—'}", "",
                  "**Transcript:**", "", best["transcript"], "",
                  "## Top-N transcripts", ""]
        for a in transcribed:
            lines += [f"### #{a['rank']} — Library ID {a['archive_id']} "
                      f"({a['days_running']} days)", "",
                      f"**Copy:** {a.get('ad_text') or '—'}", "",
                      f"**Transcript:** {a['transcript']}", ""]
    return "\n".join(lines)
