"""Application configuration using Pydantic Settings."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Scheduler settings
    retrain_schedule_hour: int = 2
    retrain_schedule_minute: int = 0
    retrain_timezone: str = "UTC"
    retrain_enabled: bool = True
    retrain_timeout_seconds: int = 300

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
