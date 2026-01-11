"""
Configuration for DiaTrans application.
Loads environment variables and sets up paths.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

# Base directories
BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"
DOWNLOADS_DIR = BASE_DIR / "downloads"
MODELS_DIR = BASE_DIR / "models"

# Ensure directories exist
for dir_path in [DATA_DIR, DOWNLOADS_DIR, MODELS_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

# Database
DATABASE_URL = f"sqlite:///{DATA_DIR}/diatrans.db"

# Hugging Face
HF_TOKEN = os.getenv("HF_TOKEN", "")
HF_MODEL_NAME = "pyannote/speaker-diarization-3.1"

# MLX Whisper Configuration
# MLX-community models: https://huggingface.co/mlx-community
# Available: tiny, base, small, medium, large-v1, large-v2, large-v3, large-v3-turbo
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "mlx-community/whisper-large-v3-turbo")

# Audio processing
SAMPLE_RATE = 16000  # Pyannote requires 16kHz
MONO = True

# Transcription settings
WORD_TIMESTAMPS = True  # Required for alignment
LANGUAGE = os.getenv("LANGUAGE", "auto")  # auto-detect or specify like "de"

# Task settings
MAX_UPLOAD_SIZE = 500 * 1024 * 1024  # 500MB
ALLOWED_AUDIO_EXTENSIONS = {".wav", ".mp3", ".mp4", ".m4a", ".ogg", ".flac", ".aac", ".wma"}

# CORS
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",")

# Colors for speakers (hex codes)
DEFAULT_SPEAKER_COLORS = [
    "#3b82f6",  # blue
    "#ef4444",  # red
    "#22c55e",  # green
    "#f59e0b",  # amber
    "#8b5cf6",  # violet
    "#ec4899",  # pink
    "#14b8a6",  # teal
    "#f97316",  # orange
]


# Pyannote settings
PYANNOTE_USE_AUTH_TOKEN = HF_TOKEN
