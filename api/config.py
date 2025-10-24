"""
Configuration management for CosmicPulse API
Loads environment variables and provides configuration settings
"""
import os
from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # Application
    app_name: str = "CosmicPulse API"
    app_version: str = "0.1.0"
    debug: bool = False
    
    # Database
    database_url: str = "postgresql://cosmic:cosmic@localhost:5432/cosmicpulse"
    db_echo: bool = False  # SQL query logging
    
    # Redis
    redis_url: str = "redis://localhost:6379"
    redis_db: int = 0
    
    # MinIO / S3
    minio_endpoint: str = "localhost:9000"
    minio_access_key: str = "cosmic"
    minio_secret_key: str = "cosmic123"
    minio_secure: bool = False  # Use HTTPS
    minio_bucket_skymaps: str = "skymaps"
    minio_bucket_artifacts: str = "artifacts"
    
    # API Settings
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_workers: int = 1
    api_reload: bool = True
    
    # CORS
    cors_origins: list[str] = [
        "http://localhost:3000",
        "http://localhost:8000",
    ]
    
    # Pagination
    max_page_size: int = 100
    default_page_size: int = 20
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()


# Convenience function to get settings
settings = get_settings()

