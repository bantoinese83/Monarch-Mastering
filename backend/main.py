import logging
import mimetypes
import os
import shutil
import tempfile
import uuid
from contextlib import asynccontextmanager, suppress
from datetime import UTC, datetime
from pathlib import Path

from fastapi import BackgroundTasks, Depends, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session, select

from .config import settings
from .database import create_db_and_tables, engine, get_session
from .mastering_config import MasteringConfig
from .mastering_engine import MasteringEngine
from .models import MasteringTask
from .schemas import ProcessingStartResponse, TaskResponse

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("MastermindBackend")

ALLOWED_EXTENSIONS = frozenset({".wav", ".mp3", ".flac", ".aiff", ".aif", ".ogg"})


def _cors_allow_origins() -> tuple[list[str], bool]:
    """Return (origins, allow_credentials). Browser spec disallows credentials with wildcard."""
    raw = settings.CORS_ORIGINS.strip()
    if raw == "*":
        return ["*"], False
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    if not parts:
        return ["*"], False
    return parts, False


@asynccontextmanager
async def lifespan(_app: FastAPI):
    create_db_and_tables()
    logger.info("Database ready; mastering engine loaded.")
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Professional mastering engine with vectorized DSP.",
    version="1.0.0",
    lifespan=lifespan,
)

_origins, _creds = _cors_allow_origins()
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=_creds,
    allow_methods=["*"],
    allow_headers=["*"],
)

mastering_config = MasteringConfig(
    target_lufs=settings.TARGET_LUFS,
    target_peak_db=settings.TARGET_PEAK_DB,
    tube_drive_db=settings.TUBE_DRIVE_DB,
    tape_drive_db=settings.TAPE_DRIVE_DB,
    air_shelf_gain_db=settings.AIR_SHELF_GAIN_DB,
    bass_mono_hz=settings.BASS_MONO_HZ,
    mb_cross_low_hz=settings.MB_CROSS_LOW_HZ,
    mb_cross_high_hz=settings.MB_CROSS_HIGH_HZ,
    mb_low_thresh_db=settings.MB_LOW_THRESH_DB,
    mb_mid_thresh_db=settings.MB_MID_THRESH_DB,
    mb_high_thresh_db=settings.MB_HIGH_THRESH_DB,
    mb_ratio=settings.MB_RATIO,
    mb_knee=settings.MB_KNEE,
    clipper_threshold_db=settings.CLIPPER_THRESHOLD_DB,
    exciter_drive=settings.EXCITER_DRIVE,
    dynamic_eq_threshold_db=settings.DYNAMIC_EQ_THRESHOLD_DB,
)
mastering_engine = MasteringEngine(mastering_config)


def _safe_client_filename(name: str | None) -> str:
    """Use basename only to avoid path traversal in stored paths and outputs."""
    base = Path(name or "track").name
    if not base or base in {".", ".."}:
        return "track"
    return base


def _extension_ok(name: str) -> bool:
    return Path(name).suffix.lower() in ALLOWED_EXTENSIONS


def _unlink_quiet(path: str) -> None:
    with suppress(OSError):
        os.unlink(path)


def _task_to_response(db_task: MasteringTask) -> dict:
    data = db_task.model_dump()
    if not data.get("stats"):
        data["stats"] = None
    data["download_url"] = db_task.download_url
    data["original_url"] = db_task.original_url
    return data


def run_mastering_task(task_id: str, input_path: str, output_path: str) -> None:
    """Background render: updates DB as stages complete."""
    with Session(engine) as session:
        db_task = session.get(MasteringTask, task_id)
        if not db_task:
            return

        try:
            logger.info("Rendering task %s", task_id)
            db_task.status = "processing"
            session.add(db_task)
            session.commit()

            stats = mastering_engine.process(input_path, output_path)

            db_task.status = "completed"
            db_task.stats = stats
            db_task.completed_at = datetime.now(UTC)
            db_task.output_path = output_path
            session.add(db_task)
            session.commit()
            logger.info("Task %s completed.", task_id)

        except Exception as e:
            logger.exception("Render error on task %s", task_id)
            db_task.status = "error"
            db_task.error = str(e)
            session.add(db_task)
            session.commit()


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": settings.PROJECT_NAME}


@app.post("/api/master", response_model=ProcessingStartResponse)
async def master_audio(
    request: Request,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
):
    """Queue mastering for an uploaded stereo or mono audio file."""
    cl = request.headers.get("content-length")
    if cl is not None:
        try:
            if int(cl) > settings.MAX_UPLOAD_BYTES:
                raise HTTPException(
                    status_code=413,
                    detail="File is too large. Try a file under 50 MB.",
                )
        except ValueError:
            pass

    safe_name = _safe_client_filename(file.filename)
    logger.info("Incoming track: %s", safe_name)

    if not _extension_ok(safe_name):
        raise HTTPException(
            status_code=400,
            detail="That file type is not supported. Use WAV, MP3, FLAC, AIFF, or OGG.",
        )

    task_id = str(uuid.uuid4())
    input_path = settings.UPLOAD_DIR / f"{task_id}_{safe_name}"
    stem = Path(safe_name).stem
    output_filename = f"master_{task_id}_{stem}.wav"
    output_path = settings.MASTERED_DIR / output_filename

    try:
        with open(input_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except OSError as e:
        logger.error("Failed to save upload: %s", e)
        raise HTTPException(
            status_code=500,
            detail="We could not save your file. Check disk space and try again.",
        ) from e

    db_task = MasteringTask(
        id=task_id,
        status="queued",
        original_filename=safe_name,
        input_path=str(input_path),
        filename=f"master_{safe_name}",
    )
    session.add(db_task)
    session.commit()

    background_tasks.add_task(
        run_mastering_task,
        task_id,
        str(input_path),
        str(output_path),
    )

    return {"task_id": task_id}


@app.get("/api/status/{task_id}", response_model=TaskResponse)
async def get_task_status(task_id: str, session: Session = Depends(get_session)):
    db_task = session.get(MasteringTask, task_id)
    if not db_task:
        raise HTTPException(status_code=404, detail="We could not find that session.")
    return _task_to_response(db_task)


@app.get("/api/history", response_model=list[TaskResponse])
async def get_task_history(limit: int = 10, session: Session = Depends(get_session)):
    statement = select(MasteringTask).order_by(MasteringTask.created_at.desc()).limit(limit)
    results = session.exec(statement).all()
    return [_task_to_response(t) for t in results]


@app.get("/api/original/{task_id}")
async def stream_original(task_id: str, session: Session = Depends(get_session)):
    db_task = session.get(MasteringTask, task_id)
    if not db_task or not db_task.input_path:
        raise HTTPException(status_code=404, detail="Source file is not available.")

    if not os.path.exists(db_task.input_path):
        raise HTTPException(status_code=404, detail="Source file is missing from storage.")

    media_type, _ = mimetypes.guess_type(db_task.original_filename or "")
    return FileResponse(
        path=db_task.input_path,
        media_type=media_type or "application/octet-stream",
        filename=db_task.original_filename or "original",
    )


@app.get("/api/download/{task_id}")
async def download_mastered(task_id: str, session: Session = Depends(get_session)):
    db_task = session.get(MasteringTask, task_id)
    if not db_task or db_task.status != "completed":
        raise HTTPException(status_code=404, detail="Your master is not ready yet.")

    if db_task.output_path and os.path.exists(db_task.output_path):
        out_name = Path(db_task.original_filename or "master.wav").stem + "_mastered.wav"
        return FileResponse(
            path=db_task.output_path,
            filename=out_name,
            media_type="audio/wav",
        )
    raise HTTPException(status_code=404, detail="The mastered file was not found.")


@app.get("/api/export/mp3/{task_id}")
async def export_mp3(
    task_id: str,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_session),
):
    """Optional 320 kbps MP3; requires FFmpeg on the server (used by pydub)."""
    db_task = session.get(MasteringTask, task_id)
    if not db_task or db_task.status != "completed":
        raise HTTPException(status_code=404, detail="Your master is not ready yet.")

    wav_path = db_task.output_path
    if not wav_path or not os.path.exists(wav_path):
        raise HTTPException(status_code=404, detail="The mastered file was not found.")

    try:
        from pydub import AudioSegment
    except ImportError as e:
        raise HTTPException(
            status_code=503,
            detail="MP3 export is not enabled on this server.",
        ) from e

    fd, tmp_path = tempfile.mkstemp(suffix=".mp3")
    os.close(fd)
    try:
        seg = AudioSegment.from_wav(wav_path)
        seg.export(tmp_path, format="mp3", bitrate="320k")
    except Exception as e:
        _unlink_quiet(tmp_path)
        logger.warning("MP3 export failed: %s", e)
        raise HTTPException(
            status_code=503,
            detail="MP3 export needs FFmpeg installed on the server. Use WAV export instead.",
        ) from e

    background_tasks.add_task(_unlink_quiet, tmp_path)
    mp3_name = Path(db_task.original_filename or "track").stem + "_mastered.mp3"
    return FileResponse(tmp_path, filename=mp3_name, media_type="audio/mpeg")




def _mount_frontend_spa() -> None:
    """Serve Vite production build (`frontend/dist`) with SPA fallback."""
    dist = (settings.BASE_DIR / "frontend" / "dist").resolve()
    index = dist / "index.html"
    if not index.is_file():
        logger.warning(
            "Frontend bundle missing at %s — API only. Build UI: cd frontend && npm run build",
            index,
        )
        return

    assets = dist / "assets"
    if assets.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets)), name="frontend_assets")

    @app.get("/{spa_path:path}", include_in_schema=False)
    async def spa_catch_all(spa_path: str) -> FileResponse:
        if spa_path.startswith("api"):
            raise HTTPException(status_code=404, detail="Not found")
        target = (dist / spa_path).resolve()
        try:
            target.relative_to(dist)
        except ValueError as e:
            raise HTTPException(status_code=404, detail="Not found") from e
        if spa_path and target.is_file():
            return FileResponse(target)
        return FileResponse(index)


_mount_frontend_spa()

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
        workers=1,
    )
