# Playwright + ffmpeg + faster-whisper, pinned to Python 3.12 (clean whisper wheels).
FROM mcr.microsoft.com/playwright/python:v1.49.0-jammy

WORKDIR /app

# ffmpeg is needed by faster-whisper to decode the mp4 audio track
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && playwright install chromium

COPY src ./src

ENTRYPOINT ["python", "-m", "src.index"]
