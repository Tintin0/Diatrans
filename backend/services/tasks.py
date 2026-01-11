"""
Background task management for long-running transcription jobs.
"""
from __future__ import annotations

import json
import logging
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from backend.core.database import get_db
from backend.models.transcription import Segment, SpeakerMapping, Transcription
from backend.services.alignment import get_alignment_service
from backend.services.transcription import get_transcription_service

# Lazy import diarization to avoid startup issues
_diarization_service = None

def _get_diarization_service():
    global _diarization_service
    if _diarization_service is None:
        from backend.services.diarization import get_diarization_service as gds
        _diarization_service = gds()
    return _diarization_service

logger = logging.getLogger(__name__)


@dataclass
class TaskStatus:
    """Status of a background task."""
    task_id: str
    status: str  # pending, processing, completed, failed
    progress: float = 0.0
    message: str = ""
    transcription_id: int | None = None
    error: str | None = None
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "status": self.status,
            "progress": self.progress,
            "message": self.message,
            "transcription_id": self.transcription_id,
            "error": self.error,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


class TaskManager:
    """
    Manages background transcription tasks using thread pool.
    """

    def __init__(self, max_workers: int = 2):
        """
        Initialize the task manager.

        Args:
            max_workers: Maximum number of concurrent transcription jobs.
        """
        self._tasks: dict[str, TaskStatus] = {}
        self._executor = ThreadPoolExecutor(max_workers=max_workers)
        self._max_workers = max_workers

    def submit_task(
        self,
        audio_path: str | Path,
        filename: str,
        language: str = "auto",
    ) -> str:
        """
        Submit a new transcription task.

        Args:
            audio_path: Path to the audio file.
            filename: Original filename.
            language: Language code or "auto" for detection.

        Returns:
            Task ID for tracking progress.
        """
        task_id = str(uuid.uuid4())

        # Create initial task status
        self._tasks[task_id] = TaskStatus(
            task_id=task_id,
            status="pending",
            message="Task queued",
        )

        # Submit to executor
        self._executor.submit(
            self._run_transcription_task,
            task_id,
            audio_path,
            filename,
            language,
        )

        logger.info(f"Submitted task {task_id} for {filename}")
        return task_id

    def _update_task(
        self,
        task_id: str,
        status: str | None = None,
        progress: float | None = None,
        message: str | None = None,
        transcription_id: int | None = None,
        error: str | None = None,
    ) -> None:
        """Update task status."""
        if task_id in self._tasks:
            task = self._tasks[task_id]
            if status is not None:
                task.status = status
            if progress is not None:
                task.progress = progress
            if message is not None:
                task.message = message
            if transcription_id is not None:
                task.transcription_id = transcription_id
            if error is not None:
                task.error = error
            task.updated_at = datetime.now().isoformat()

    def _run_transcription_task(
        self,
        task_id: str,
        audio_path: str | Path,
        filename: str,
        language: str,
    ) -> None:
        """
        Run the full transcription pipeline in a background thread.
        """
        try:
            # Update to processing
            self._update_task(
                task_id,
                status="processing",
                progress=0.0,
                message="Starting transcription...",
            )

            # Get services
            transcription_service = get_transcription_service()
            alignment_service = get_alignment_service()

            # Step 1: Transcribe (progress 0-40%)
            self._update_task(
                task_id,
                progress=0.1,
                message="Loading Whisper model...",
            )

            result = transcription_service.transcribe(
                audio_path,
                language=language if language != "auto" else None,
            )

            self._update_task(
                task_id,
                progress=0.4,
                message="Transcription complete. Starting diarization...",
            )

            # Step 2: Diarize (progress 40-70%)
            self._update_task(
                task_id,
                progress=0.5,
                message="Loading diarization model...",
            )

            # Step 2: Diarize (progress 40-70%) - with fallback
            try:
                diarization_service_obj = _get_diarization_service()
                diarization_segments = diarization_service_obj.diarize(audio_path)
                self._update_task(
                    task_id,
                    progress=0.7,
                    message="Diarization complete. Aligning results...",
                )

                # Step 3: Align (progress 70-90%)
                aligned_segments = alignment_service.align(
                    result["segments"],
                    diarization_segments,
                )
                speaker_mappings = alignment_service.create_speaker_mappings(aligned_segments)
            except Exception as e:
                logger.warning(f"Diarization failed, using single speaker: {e}")
                # Fallback: Assign all segments to a single speaker
                aligned_segments = [
                    {
                        **seg,
                        "speaker": "SPEAKER_00",
                    }
                    for seg in result["segments"]
                ]
                speaker_mappings = {
                    "SPEAKER_00": {
                        "display_name": "Sprecher 1",
                        "color": "#3b82f6",
                        "segment_count": len(aligned_segments),
                        "total_duration": sum(s["end"] - s["start"] for s in result["segments"]),
                    }
                }

            self._update_task(
                task_id,
                progress=0.9,
                message="Saving results...",
            )

            # Step 4: Save to database (progress 90-100%)
            self._update_task(
                task_id,
                progress=0.9,
                message="Saving results...",
            )

            with get_db() as db:
                # Create transcription record
                transcription = Transcription(
                    filename=filename,
                    file_path=str(audio_path),
                    duration=result["duration"],
                    status="completed",
                    language=result.get("language"),
                    text=result["text"],
                )
                db.add(transcription)
                db.flush()

                # Create segment records
                for seg in aligned_segments:
                    segment = Segment(
                        transcription_id=transcription.id,
                        start=seg["start"],
                        end=seg["end"],
                        speaker_id=seg["speaker"],
                        text=seg["text"],
                        words=json.dumps(seg.get("words", [])) if "words" in seg else None,
                    )
                    db.add(segment)

                # Create speaker mapping records
                for speaker_id, mapping in speaker_mappings.items():
                    speaker_mapping = SpeakerMapping(
                        transcription_id=transcription.id,
                        speaker_id=speaker_id,
                        display_name=mapping["display_name"],
                        color=mapping["color"],
                    )
                    db.add(speaker_mapping)

                db.commit()

                self._update_task(
                    task_id,
                    status="completed",
                    progress=1.0,
                    message="Transcription complete",
                    transcription_id=transcription.id,
                )

                logger.info(
                    f"Task {task_id} completed: transcription_id={transcription.id}"
                )

        except Exception as e:
            logger.error(f"Task {task_id} failed: {e}", exc_info=True)
            self._update_task(
                task_id,
                status="failed",
                error=str(e),
                message=f"Error: {str(e)}",
            )

    def get_task_status(self, task_id: str) -> TaskStatus | None:
        """Get the status of a task."""
        return self._tasks.get(task_id)

    def get_all_tasks(self) -> list[TaskStatus]:
        """Get all task statuses."""
        return list(self._tasks.values())

    def cleanup_old_tasks(self, max_age_hours: int = 24) -> None:
        """Remove tasks older than specified hours."""
        from datetime import timedelta

        cutoff = datetime.now() - timedelta(hours=max_age_hours)
        to_remove = []

        for task_id, task in self._tasks.items():
            try:
                task_time = datetime.fromisoformat(task.created_at)
                if task_time < cutoff and task.status in ("completed", "failed"):
                    to_remove.append(task_id)
            except ValueError:
                pass

        for task_id in to_remove:
            del self._tasks[task_id]

        if to_remove:
            logger.info(f"Cleaned up {len(to_remove)} old tasks")


# Global singleton
_task_manager = None


def get_task_manager() -> TaskManager:
    """Get or create the task manager singleton."""
    global _task_manager
    if _task_manager is None:
        _task_manager = TaskManager()
    return _task_manager
