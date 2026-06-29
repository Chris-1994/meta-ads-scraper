# Meta Ads Library Scraper + Ranking + Idea Generation — Design

**Date:** 2026-06-29

## Goal
Scrape all active ads from a single advertiser's Meta Ads Library Page, rank them to
surface the proven winner, transcribe the top-N video ads, and produce a report that
Claude reads to deliver: the best video + 3 new Meta video-ad concepts.

## Decisions
- **Access:** Playwright headless browser scrape, run in Docker.
- **Target:** A single advertiser Page (Page ID or Ads Library URL) + country.
- **Ranking:** Longevity-weighted — `days_running*w_long + variants*w_var + recency*w_rec`.
  No performance metrics are public, so longevity is the primary winner-proxy.
- **Scope:** Scrape all metadata, rank, then download + transcribe only the top N (default 5).
- **Transcription:** faster-whisper `base`.
- **Creative output:** The pipeline writes `report.md`/`report.json` (deterministic).
  Claude reads it in-conversation and writes the best-video pick + 3 ad concepts.

## Architecture
```
scrape (Playwright) -> rank (deterministic) -> download top-N -> transcribe -> report
```
```
src/
  config/settings.py      # args, weights, paths, N, country
  scraper/ads_scraper.py  # load page, scroll, extract ad cards; capture per-ad mp4 URL
  ranking/ranker.py       # group variants, longevity-weighted scoring (pure)
  download/video_downloader.py  # fetch mp4 bytes to data/videos
  transcribe/transcriber.py     # faster-whisper -> data/transcripts
  report/reporter.py            # emit report.json + report.md
  index.py                # orchestrates the stages
```

## Data shape (per ad)
`archive_id, status, start_date, days_running, ad_text, video_url?, score, variant_count`

## Resumability (per web-scraping rules)
- `data/ads.json` written incrementally; re-runs skip already-scraped archive IDs.
- Downloads and transcripts skip files that already exist.

## Ranking detail
1. Normalize ad_text, group near-identical creatives -> `variant_count = group size`.
2. `days_running = today - start_date`.
3. `score = days_running*w_long + variant_count*w_var + recency*w_rec`.
4. Dedup to one representative per group; sort desc. Top 1 = best; top N processed.

## Out of scope
- Cross-advertiser keyword search (single Page only).
- Political/issue-ad spend data.
- Auto-generating video — concepts are written briefs only.
