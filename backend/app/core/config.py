from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from pathlib import Path

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="ATLAS_", extra="ignore")

    groq_api_key: SecretStr
    groq_model: str
    db_path: Path = Path(__file__).resolve().parents[3] / "data" / "atlas.db"

@lru_cache
def get_settings() -> Settings:
    return Settings()