from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Natural Language Data Query Engine"
    debug: bool = False
    max_upload_size_mb: int = 25
    max_result_rows: int = 500
    allowed_origins: str = "http://localhost:5173"
    storage_dir: Path = Path(__file__).resolve().parents[2] / ".data"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def allowed_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

