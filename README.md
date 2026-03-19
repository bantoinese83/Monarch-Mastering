# Monarch Mastering

Professional-grade mastering pipeline (vectorized DSP in Python) with a static web UI served by FastAPI.

## Requirements

- Python 3.11+
- FFmpeg (optional, only if you use **MP3 export** — pydub shells out to FFmpeg)

## Setup

```bash
python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Run the app

From the project root:

```bash
python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000).

## Configuration

Create a `.env` file next to `requirements.txt` (optional). Common variables:

| Variable | Description |
|----------|-------------|
| `STORAGE_DIR` | Where uploads, SQLite DB, and masters are stored (default: `./storage`) |
| `CORS_ORIGINS` | `*` or comma-separated list (e.g. `https://app.example.com`) |
| `MAX_UPLOAD_BYTES` | Max upload size (default ~50 MiB) |
| `TARGET_LUFS` | Integrated loudness target (default `-14`) |

DSP tuning (tubes, multiband, clipper, etc.) matches the fields in `backend/config.py`.

## Quality checks

```bash
pip install -r requirements-dev.txt
ruff check backend tests
pytest
```

## Troubleshooting

| Symptom | What to check |
|---------|----------------|
| **MP3 export fails** | Install FFmpeg and ensure `ffmpeg` is on your `PATH`. WAV export always works. |
| **413 on upload** | File exceeds `MAX_UPLOAD_BYTES` or reverse proxy body limit. |
| **Empty spectrograms** | Check logs — spectrogram generation is best-effort and skipped on failure. |
| **SQLite locked** | Use a single uvicorn worker (default in `main.py`) for SQLite. |

## Layout

- `backend/` — FastAPI app, SQLModel persistence, DSP in `backend/dsp/`
- `frontend/` — Static HTML/CSS/JS (served from `/`)
- `storage/` — Created at runtime (gitignored): `uploads/`, `mastered/`, `mastermind.db`
