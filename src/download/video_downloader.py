"""Download a captured mp4 URL to disk. Skips files that already exist."""
from pathlib import Path

import requests

from src.config.settings import VIDEO_DIR

_HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}


def download_video(archive_id: str, url: str) -> Path | None:
    VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    dest = VIDEO_DIR / f"{archive_id}.mp4"
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    try:
        with requests.get(url, headers=_HEADERS, stream=True, timeout=120) as r:
            r.raise_for_status()
            with open(dest, "wb") as f:
                for chunk in r.iter_content(chunk_size=1 << 16):
                    f.write(chunk)
    except (requests.RequestException, OSError) as e:
        print(f"  ! download failed for {archive_id}: {e}")
        dest.unlink(missing_ok=True)
        return None
    return dest
