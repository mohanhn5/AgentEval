"""Tests for the Phase 1 configuration boundary."""

from agenteval.config import Settings


def test_settings_use_safe_local_defaults() -> None:
    settings = Settings(_env_file=None)

    assert settings.gemini_api_key == ""
    assert settings.gemini_model == "gemini-3.8-flash"
    assert settings.database_path.as_posix() == "data/agenteval.db"
    assert settings.log_level == "INFO"

