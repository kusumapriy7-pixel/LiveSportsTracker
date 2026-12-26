"""
config.py
─────────
Loads all settings from the .env file using Pydantic's BaseSettings.
Every other module imports from here — secrets never appear in code.

The .env file is searched by walking up from this file's location,
so it works whether the app is started from the project root,
the backend/ folder, or during pytest runs.
"""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


def _find_env_file() -> Path:
    """Walk up the directory tree from this file until we find .env."""
    current = Path(__file__).resolve().parent
    for _ in range(6):  # search up to 6 levels up
        candidate = current / ".env"
        if candidate.exists():
            return candidate
        current = current.parent
    # Fall back to current working directory
    return Path(".env")


class Settings(BaseSettings):
    # App
    app_name: str = "Live Sports Tracker"
    debug: bool = False

    # Cricket API
    cricket_api_key: str
    cricket_api_base_url: str = "https://api.cricapi.com/v1"

    # Database
    database_url: str

    # Auth
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # Redis (optional — won't crash if not set)
    redis_url: str = "redis://localhost:6379"

    model_config = SettingsConfigDict(
        env_file=str(_find_env_file()),
        env_file_encoding="utf-8",
        case_sensitive=False,
    )


# Single shared instance — import this everywhere:
#   from app.core.config import settings
settings = Settings()
