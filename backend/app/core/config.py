"""Application configuration loaded from environment variables."""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Academic Thesis Intelligence Platform"
    environment: str = "development"

    database_url: str = "sqlite:///./atip.db"

    storage_dir: Path = BASE_DIR / "storage"
    chroma_dir: Path = BASE_DIR / "storage" / "chroma"

    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-sonnet-5"
    mock_llm: bool = False

    cors_origins: list[str] = ["http://localhost:3000"]

    def ensure_dirs(self) -> None:
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.chroma_dir.mkdir(parents=True, exist_ok=True)
        (self.storage_dir / "uploads").mkdir(parents=True, exist_ok=True)
        (self.storage_dir / "exports").mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_dirs()
    return settings
