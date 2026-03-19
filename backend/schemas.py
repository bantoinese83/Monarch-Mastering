from datetime import datetime

from pydantic import BaseModel


class Stats(BaseModel):
    initial_lufs: float
    lufs: float
    peak_db: float
    dr: float
    stereo_width: float
    process_time: float

class TaskResponse(BaseModel):
    id: str
    status: str
    original_filename: str | None = None
    stats: Stats | None = None
    download_url: str | None = None
    original_url: str | None = None
    created_at: datetime
    completed_at: datetime | None = None
    error: str | None = None

class ProcessingStartResponse(BaseModel):
    task_id: str
