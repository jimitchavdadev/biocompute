"""BioCompute configuration."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    app_name: str = "BioCompute"
    app_version: str = "1.0.0"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "sqlite+aiosqlite:///./biocompute_local.db"
    jwt_secret: str = "dev-biocompute-secret-key-min-32-chars-change-prod"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 720
    data_dir: Path = Path(__file__).resolve().parents[3] / "data"
    cors_origins: str = "http://localhost:22300,http://127.0.0.1:22300"
    seed_demo_data: bool = True

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    s.data_dir.mkdir(parents=True, exist_ok=True)
    (s.data_dir / "datasets").mkdir(parents=True, exist_ok=True)
    return s
