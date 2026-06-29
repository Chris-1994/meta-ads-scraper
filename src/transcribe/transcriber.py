"""Transcribe a video file with faster-whisper. Caches transcripts to disk."""
from pathlib import Path

from faster_whisper import WhisperModel

from src.config.settings import TRANSCRIPT_DIR

_model: WhisperModel | None = None


def _get_model(name: str) -> WhisperModel:
    global _model
    if _model is None:
        # int8 keeps it fast and light on CPU inside the container
        _model = WhisperModel(name, device="cpu", compute_type="int8")
    return _model


def transcribe(archive_id: str, video_path: Path, model_name: str = "base") -> str:
    TRANSCRIPT_DIR.mkdir(parents=True, exist_ok=True)
    dest = TRANSCRIPT_DIR / f"{archive_id}.txt"
    if dest.exists() and dest.stat().st_size > 0:
        return dest.read_text()

    model = _get_model(model_name)
    # force English: these are US ads, and auto-detect hallucinates other
    # languages on music-only / low-speech videos
    segments, _ = model.transcribe(str(video_path), vad_filter=True, language="en")
    text = " ".join(seg.text.strip() for seg in segments).strip()
    dest.write_text(text)
    return text
