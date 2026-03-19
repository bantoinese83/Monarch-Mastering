import uuid
from datetime import UTC, datetime
from typing import Any

from sqlmodel import JSON, Column, Field, SQLModel


def _utc_now() -> datetime:
    return datetime.now(UTC)


class MasteringTask(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    status: str = Field(default="queued") # queued, processing, completed, error
    
    filename: str | None = None
    original_filename: str | None = None
    
    input_path: str | None = None
    output_path: str | None = None
    
    # Store JSON stats
    stats: dict[str, Any] | None = Field(default=None, sa_column=Column(JSON))
    error: str | None = None
    
    created_at: datetime = Field(default_factory=_utc_now)
    completed_at: datetime | None = None

    @property
    def download_url(self) -> str:
        return f"/api/download/{self.id}"

    @property
    def original_url(self) -> str:
        return f"/api/original/{self.id}"
