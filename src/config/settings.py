"""Configuration, paths and runtime defaults for the pipeline."""
from dataclasses import dataclass, field
from pathlib import Path

DATA_DIR = Path("data")
ADS_JSON = DATA_DIR / "ads.json"
VIDEO_DIR = DATA_DIR / "videos"
TRANSCRIPT_DIR = DATA_DIR / "transcripts"
REPORT_MD = DATA_DIR / "report.md"
REPORT_JSON = DATA_DIR / "report.json"

ADS_LIBRARY_BASE = "https://www.facebook.com/ads/library/"


@dataclass
class RankWeights:
    longevity: float = 1.0   # points per day the ad has been running
    variants: float = 5.0    # points per duplicate variant of the same creative
    recency: float = 0.1     # small bonus per day, rewards still-fresh long runners


@dataclass
class Settings:
    page_id: str             # numeric Page ID, or a full Ads Library URL
    country: str = "US"
    top_n: int = 5
    whisper_model: str = "base"
    headless: bool = True
    max_scroll: int = 120    # safety cap on scroll iterations
    weights: RankWeights = field(default_factory=RankWeights)

    def library_url(self) -> str:
        """Build the Ads Library URL for this advertiser Page."""
        if self.page_id.startswith("http"):
            return self.page_id
        return (
            f"{ADS_LIBRARY_BASE}?active_status=active&ad_type=all"
            f"&country={self.country}&view_all_page_id={self.page_id}&media_type=all"
        )

    def single_ad_url(self, archive_id: str) -> str:
        return f"{ADS_LIBRARY_BASE}?id={archive_id}"
