from pathlib import Path
from typing import Self

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    PROJECT_NAME: str = "Monarch Mastering AI"
    API_V1_STR: str = "/api"

    # Comma-separated origins, or "*" for any origin (credentials disabled for "*")
    CORS_ORIGINS: str = "*"
    # Max upload size (bytes); enforced via Content-Length when present
    MAX_UPLOAD_BYTES: int = 52_428_800  # 50 MiB

    # Paths — upload/mastered dirs and DB URL are derived from STORAGE_DIR
    BASE_DIR: Path = Path(__file__).resolve().parent.parent
    STORAGE_DIR: Path = BASE_DIR / "storage"
    UPLOAD_DIR: Path = Field(default_factory=lambda: Path("."), init=False)
    MASTERED_DIR: Path = Field(default_factory=lambda: Path("."), init=False)
    DATABASE_URL: str = Field(default="", init=False)
    
    # Target loudness/peak
    TARGET_LUFS: float = -14.0
    TARGET_PEAK_DB: float = -1.0
    TILT_GAIN_DB: float = 0.5
    LIMITER_OVERSAMPLING: int = 4
    
    # Human v3.0 Settings
    TUBE_DRIVE_DB: float = 1.05
    TAPE_DRIVE_DB: float = 1.03
    AIR_SHELF_GAIN_DB: float = 0.8
    BASS_MONO_HZ: float = 95.0

    # SOTA v4.0 Multiband
    MB_CROSS_LOW_HZ: float = 200.0
    MB_CROSS_HIGH_HZ: float = 3500.0
    MB_LOW_THRESH_DB: float = -20.0
    MB_MID_THRESH_DB: float = -16.0
    MB_HIGH_THRESH_DB: float = -18.0
    MB_RATIO: float = 1.6
    MB_KNEE: float = 8.0
    
    # SOTA v5.0 Dynamics
    CLIPPER_THRESHOLD_DB: float = -0.3
    EXCITER_DRIVE: float = 1.2
    DYNAMIC_EQ_THRESHOLD_DB: float = -14.0

    @model_validator(mode="after")
    def _derive_storage_paths(self) -> Self:
        storage = self.STORAGE_DIR.resolve()
        self.UPLOAD_DIR = storage / "uploads"
        self.MASTERED_DIR = storage / "mastered"
        self.DATABASE_URL = f"sqlite:///{storage / 'mastermind.db'}"
        return self


settings = Settings()

# Ensure directories exist
settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
settings.MASTERED_DIR.mkdir(parents=True, exist_ok=True)
