"""Application configuration."""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """App settings with defaults."""

    DATABASE_URL: str = "sqlite:///./leads.db"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
