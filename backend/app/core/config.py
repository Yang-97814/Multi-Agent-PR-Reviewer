"""Application configuration management."""
import os
from functools import lru_cache
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    # Application
    APP_NAME: str = "Multi-Agent PR Reviewer"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # GitHub
    GITHUB_TOKEN: Optional[str] = None

    # LLM
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_MODEL: str = "gpt-4o-mini"
    LLM_TIMEOUT: int = 60
    LLM_MAX_TOKENS: int = 2048
    USE_MOCK_REVIEWER: bool = False

    # Database
    DATABASE_URL: str = "sqlite:///./pr_reviewer.db"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
