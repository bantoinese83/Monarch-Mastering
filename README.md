# Monarch Mastering

Professional-grade mastering pipeline (vectorized DSP in Python) with a **React + Vite** UI (Tailwind v4, shadcn/ui) served from `frontend/dist` by FastAPI.

## Requirements

- Python 3.11+
- Node.js 20+ (for the frontend: `cd frontend && npm install && npm run build`)
- FFmpeg (optional, only if you use **MP3 export** — pydub shells out to FFmpeg)

## Setup

```bash
python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Run the app

**1. Build the UI** (once, or after UI changes):

```bash
cd frontend && npm install && npm run build && cd ..
```

**2. API + static UI** from the project root:

```bash
python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000).

**Frontend development** (hot reload, API proxied to port 8000): in one terminal run uvicorn as above; in another:

```bash
cd frontend && npm run dev
```

Use the Vite URL (e.g. `http://127.0.0.1:5173`). If `frontend/dist` is missing, the API still runs; the server logs a note that only `/api/*` is available until you build.

## Configuration

Create a `.env` file next to `requirements.txt` (optional). Common variables:

| Variable | Description |
|----------|-------------|
| `STORAGE_DIR` | Where uploads, SQLite DB, and masters are stored (default: `./storage`) |
| `CORS_ORIGINS` | `*` or comma-separated list (e.g. `https://app.example.com`) |
| `MAX_UPLOAD_BYTES` | Max upload size (default ~50 MiB) |
| `TARGET_LUFS` | Integrated loudness target (default `-14`) |

DSP tuning lives in `backend/mastering_config.py`. Highlights in v8:

- **Saturation** — `sat_dry` / `sat_tube_wet` / `sat_tape_wet` (auto-renormalised to sum ≈ 1).
- **Multiband** — `mb_cross_low_hz` / `mb_cross_high_hz`, per-band `mb_*_attack_ms` / `mb_*_release_ms`, `comp_sc_hpf_hz` (sidechain HPF so the glue doesn’t chase the kick).
- **Stereo** — `stereo_width_split_hz`: width only above this frequency (`0` = full-band M/S like before).
- **EQ** — `side_shelf_hz` / `side_shelf_gain_db` (air on the Side channel only).
- **Exciter** — `exciter_wet`, `exciter_hp_hz`, `exciter_drive`.
- **Ceiling** — `target_peak_db`, `clipper_threshold_db`, `limiter_lookahead_ms` / `limiter_release_ms`.

Environment overrides for the subset wired in `backend/main.py` still come from `backend/config.py` / `.env`.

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
- `frontend/` — Vite + React + TypeScript + Tailwind v4 + shadcn (`npm run dev` / `npm run build` → `frontend/dist`)
- `storage/` — Created at runtime (gitignored): `uploads/`, `mastered/`, `mastermind.db`
