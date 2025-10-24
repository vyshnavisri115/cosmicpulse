"""
Configuration for processing modules
"""
import os
from pathlib import Path

# MinIO configuration
MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT", "localhost:9000")
MINIO_ACCESS_KEY = os.getenv("MINIO_ACCESS_KEY", "cosmic")
MINIO_SECRET_KEY = os.getenv("MINIO_SECRET_KEY", "cosmic123")
MINIO_SECURE = os.getenv("MINIO_SECURE", "false").lower() == "true"
MINIO_BUCKET_SKYMAPS = os.getenv("MINIO_BUCKET_SKYMAPS", "skymaps")
MINIO_BUCKET_ARTIFACTS = os.getenv("MINIO_BUCKET_ARTIFACTS", "artifacts")

# Processing directories
PROCESSING_DIR = Path(__file__).parent
DATA_DIR = PROCESSING_DIR / "data"
CACHE_DIR = PROCESSING_DIR / "cache"
OUTPUT_DIR = PROCESSING_DIR / "output"

# Create directories if they don't exist
DATA_DIR.mkdir(exist_ok=True)
CACHE_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

# Default observatory
DEFAULT_OBSERVATORY = os.getenv("DEFAULT_OBSERVATORY", "Palomar")

# Logging configuration
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

