"""Application configuration for AgentEval.

Configuration is loaded from environment variables and an optional ``.env`` file.
The module intentionally contains no database or model-client initialization so it
can be imported safely by tests and command-line tools.
"""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration shared by AgentEval components."""

    model_config = SettingsConfigDict(
        env_prefix="AGENTEVAL_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    gemini_api_key: str = Field(default="", repr=False)
    database_path: Path = Path("data/agenteval.db")
    log_level: str = "INFO"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the cached application settings instance."""

    return Settings()

