from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

from typing import Literal

from pathlib import Path

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="ATLAS_", extra="ignore")
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    groq_api_key: SecretStr
    groq_model: str
    db_path: Path = Path(__file__).resolve().parents[3] / "data" / "atlas.db"
    history_messages: int = Field(default=10, ge=0)

@lru_cache
def get_settings() -> Settings:
    return Settings()