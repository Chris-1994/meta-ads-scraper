# Meta Ads Library — scraper, ranker & ad-idea engine

Scrapes every active ad from a single advertiser's Meta Ads Library page, ranks them by a
**longevity-weighted** score to surface the proven winner, downloads + transcribes the
top-N video ads, and writes a report. Claude then reads `data/report.md` and produces the
best-video pick plus 3 new Meta video-ad concepts.

Runs fully in Docker (Playwright headless Chromium + ffmpeg + faster-whisper).

## Why longevity?
Meta does not publish spend/impressions for commercial ads. The most reliable public proxy
for a winning ad is how **long it has run continuously** (advertisers kill losers fast),
reinforced by how many **variants** of the creative they run. For sale-burst advertisers
where everything is new, read the **variant count** as the winner signal instead. See
[`docs/DESIGN.md`](docs/DESIGN.md).

## Usage
```bash
# build once
docker compose build

# run against an advertiser Page ID (find it in the Ads Library URL: view_all_page_id=...)
docker compose run --rm scraper <PAGE_ID> --country US --top-n 5

# or pass a full Ads Library URL instead of a Page ID
docker compose run --rm scraper "https://www.facebook.com/ads/library/?...&view_all_page_id=123"
```

Outputs land in `./data/`:
- `ads.json` — all scraped ad metadata
- `report.json` / `report.md` — ranking + top-N transcripts
- `videos/` , `transcripts/` — downloaded mp4s and their transcripts (cached/resumable)

## Finding a Page ID
Open the advertiser in the [Ads Library](https://www.facebook.com/ads/library/), and copy
the `view_all_page_id=` value from the URL.

## Structure
```
src/
  config/settings.py            # args, weights, paths
  scraper/ads_scraper.py        # Playwright scrape + per-ad mp4 capture
  ranking/ranker.py             # deterministic longevity-weighted scoring
  download/video_downloader.py  # mp4 download (resumable)
  transcribe/transcriber.py     # faster-whisper (cached)
  report/reporter.py            # report.json + report.md
  index.py                      # orchestration
```
