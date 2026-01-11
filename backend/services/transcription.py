"""
Transcription service using MLX Whisper.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

import mlx_whisper

from backend.core.config import HF_TOKEN, WHISPER_MODEL, WORD_TIMESTAMPS

logger = logging.getLogger(__name__)


class TranscriptionService:
    """
    Service for audio transcription using MLX Whisper.
    Supports Whisper Large v3 Turbo for best quality.
    """

    def __init__(self, model_name: str | None = None):
        """
        Initialize the transcription service.

        Args:
            model_name: Whisper model to use. Defaults to config value.
        """
        self.model_name = model_name or WHISPER_MODEL
        self._model_loaded = False

    def transcribe(
        self,
        audio_path: str | Path,
        language: str | None = None,
        word_timestamps: bool = WORD_TIMESTAMPS,
        progress_callback: callable | None = None,
    ) -> dict:
        """
        Transcribe an audio file using MLX Whisper.

        Args:
            audio_path: Path to the audio file.
            language: Language code (e.g., 'de', 'en') or None for auto-detection.
            word_timestamps: Whether to include word-level timestamps.
            progress_callback: Optional callback for progress updates.

        Returns:
            Dictionary with transcription results containing:
                - text: Full transcript text
                - segments: List of segments with start, end, text
                - language: Detected language
                - duration: Audio duration in seconds
        """
        audio_path = Path(audio_path)

        if not audio_path.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        logger.info(f"Starting transcription with MLX Whisper ({self.model_name}): {audio_path}")

        try:
            # Set HF token for gated models
            import os
            if HF_TOKEN:
                os.environ["HF_TOKEN"] = HF_TOKEN
                os.environ["HUGGING_FACE_HUB_TOKEN"] = HF_TOKEN

            # MLX Whisper automatically downloads the model if not present
            # and caches it in ~/.cache/whisper or similar
            result = mlx_whisper.transcribe(
                str(audio_path),
                path_or_hf_repo=self.model_name,
                language=language if language != "auto" else None,
                word_timestamps=word_timestamps,
            )

            # Extract relevant information
            segments = []
            all_words = []

            for seg in result.get("segments", []):
                segment_data = {
                    "start": seg["start"],
                    "end": seg["end"],
                    "text": seg["text"].strip(),
                }

                # Add word timestamps if available
                if word_timestamps and "words" in seg:
                    words = [
                        {
                            "word": w["word"],
                            "start": w["start"],
                            "end": w["end"],
                        }
                        for w in seg["words"]
                    ]
                    segment_data["words"] = words
                    all_words.extend(words)

                segments.append(segment_data)

            response = {
                "text": result.get("text", "").strip(),
                "segments": segments,
                "language": result.get("language", None),
                "duration": result.get("duration", 0),
            }

            logger.info(
                f"Transcription completed: {len(segments)} segments, "
                f"language={response['language']}, duration={response['duration']:.2f}s"
            )

            return response

        except Exception as e:
            logger.error(f"Transcription failed: {e}")
            raise RuntimeError(f"MLX Whisper transcription failed: {e}") from e

    def get_model_info(self) -> dict:
        """Get information about the current model."""
        return {
            "model": self.model_name,
            "word_timestamps_supported": True,
            "multilingual": True,
        }


# Singleton instance
_transcription_service = None


def get_transcription_service() -> TranscriptionService:
    """Get or create the transcription service singleton."""
    global _transcription_service
    if _transcription_service is None:
        _transcription_service = TranscriptionService()
    return _transcription_service
