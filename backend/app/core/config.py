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
    groq_reasoning_effort: Literal["low", "medium", "high"] | None = "low"
    groq_max_completion_tokens: int | None = Field(default=2048, gt=0)

    gemini_api_key: SecretStr | None = None
    gemini_model: str | None = None
    gemini_max_tokens: int | None = Field(default=None, gt=0)
    gemini_reasoning_effort: str | None = None

@lru_cache
def get_settings() -> Settings:
    return Settings()