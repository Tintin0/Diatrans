"""
Speaker diarization service using Pyannote.audio 3.1.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from pyannote.audio import Pipeline

from backend.core.config import HF_MODEL_NAME, HF_TOKEN

logger = logging.getLogger(__name__)


class DiarizationService:
    """
    Service for speaker diarization using Pyannote.audio 3.1.
    Uses the Community Edition for best quality.
    """

    def __init__(self, model_name: str | None = None, token: str | None = None):
        """
        Initialize the diarization service.

        Args:
            model_name: Pyannote model name. Defaults to config value.
            token: Hugging Face token for accessing the model.
        """
        self.model_name = model_name or HF_MODEL_NAME
        self.token = token or HF_TOKEN

        if not self.token:
            raise ValueError(
                "HF_TOKEN is required for Pyannote Community model. "
                "Please accept the user conditions at: "
                "https://huggingface.co/pyannote/speaker-diarization-3.1"
            )

        self._pipeline: Pipeline | None = None

    def _load_pipeline(self) -> Pipeline:
        """Lazy load the pipeline (only when first used)."""
        if self._pipeline is None:
            logger.info(f"Loading Pyannote pipeline: {self.model_name}")
            self._pipeline = Pipeline.from_pretrained(
                self.model_name,
                use_auth_token=self.token,
            )

            # Move to GPU if available (Apple Silicon support via MPS)
            import torch
            if torch.backends.mps.is_available():
                device = torch.device("mps")
                logger.info("Using MPS (Apple Silicon GPU) for diarization")
            elif torch.cuda.is_available():
                device = torch.device("cuda")
                logger.info("Using CUDA for diarization")
            else:
                device = torch.device("cpu")
                logger.info("Using CPU for diarization")

            self._pipeline.to(device)

        return self._pipeline

    def diarize(
        self,
        audio_path: str | Path,
        num_speakers: int | None = None,
        min_speakers: int | None = None,
        max_speakers: int | None = None,
    ) -> list[dict[str, Any]]:
        """
        Perform speaker diarization on an audio file.

        Args:
            audio_path: Path to the audio file (will be resampled to 16kHz internally).
            num_speakers: Exact number of speakers (None for auto-detection).
            min_speakers: Minimum number of speakers.
            max_speakers: Maximum number of speakers.

        Returns:
            List of speaker segments with format:
                [
                    {"speaker": "SPEAKER_00", "start": 0.0, "end": 5.2},
                    {"speaker": "SPEAKER_01", "start": 5.2, "end": 10.5},
                    ...
                ]
        """
        audio_path = Path(audio_path)

        if not audio_path.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        logger.info(f"Starting diarization: {audio_path}")

        pipeline = self._load_pipeline()

        # Configure diarization parameters
        diarization_params = {}
        if num_speakers is not None:
            diarization_params["num_speakers"] = num_speakers
        if min_speakers is not None:
            diarization_params["min_speakers"] = min_speakers
        if max_speakers is not None:
            diarization_params["max_speakers"] = max_speakers

        try:
            # Run diarization
            diarization = pipeline(
                str(audio_path),
                **diarization_params,
            )

            # Convert to list of segments
            segments = []
            for turn, _, speaker in diarization.itertracks(yield_label=True):
                segments.append({
                    "speaker": speaker,
                    "start": turn.start,
                    "end": turn.end,
                })

            # Sort by start time
            segments.sort(key=lambda x: x["start"])

            logger.info(
                f"Diarization completed: {len(segments)} segments, "
                f"{len(set(s['speaker'] for s in segments))} unique speakers"
            )

            return segments

        except Exception as e:
            logger.error(f"Diarization failed: {e}")
            raise RuntimeError(f"Pyannote diarization failed: {e}") from e


# Singleton instance
_diarization_service = None


def get_diarization_service() -> DiarizationService:
    """Get or create the diarization service singleton."""
    global _diarization_service
    if _diarization_service is None:
        _diarization_service = DiarizationService()
    return _diarization_service
