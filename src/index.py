"""Entry point: orchestrate scrape -> rank -> download top-N -> transcribe -> report."""
import argparse
import json

from playwright.sync_api import sync_playwright

from src.config.settings import ADS_JSON, Settings
from src.download.video_downloader import download_video
from src.ranking.ranker import rank
from src.report.reporter import write_reports
from src.scraper.ads_scraper import capture_video_url, scrape_ads
from src.transcribe.transcriber import transcribe


def _parse_args() -> Settings:
    p = argparse.ArgumentParser(description="Meta Ads Library scraper + ranker")
    p.add_argument("page_id", help="numeric Page ID or a full Ads Library URL")
    p.add_argument("--country", default="US")
    p.add_argument("--top-n", type=int, default=5)
    p.add_argument("--whisper-model", default="base")
    p.add_argument("--no-headless", action="store_true")
    a = p.parse_args()
    return Settings(page_id=a.page_id, country=a.country, top_n=a.top_n,
                    whisper_model=a.whisper_model, headless=not a.no_headless)


def main() -> None:
    s = _parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=s.headless)
        page = browser.new_context(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                       "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
            locale="en-US",
        ).new_page()

        print(f"[1/5] Scraping ads for page {s.page_id} …")
        ads = scrape_ads(page, s)
        ADS_JSON.parent.mkdir(parents=True, exist_ok=True)
        ADS_JSON.write_text(json.dumps(ads, indent=2))
        print(f"      found {len(ads)} ad cards")

        print("[2/5] Ranking …")
        ranked = rank(ads, s.weights)

        top = ranked[: s.top_n]
        print(f"[3/5] Downloading top {len(top)} videos …")
        for a in top:
            url = capture_video_url(page, s, a["archive_id"])
            a["video_url"] = url
            if url:
                path = download_video(a["archive_id"], url)
                a["video_path"] = str(path) if path else None
        browser.close()

    print("[4/5] Transcribing …")
    for a in top:
        if a.get("video_path"):
            try:
                a["transcript"] = transcribe(a["archive_id"], a["video_path"], s.whisper_model)
            except Exception as e:  # transcription of one ad shouldn't kill the run
                print(f"  ! transcribe failed for {a['archive_id']}: {e}")

    print("[5/5] Writing report …")
    write_reports(ranked, s.page_id)
    print("Done → data/report.md")


if __name__ == "__main__":
    main()
