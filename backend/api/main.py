"""
FastAPI application for DiaTrans.
Provides REST API endpoints for transcription and speaker diarization.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Iterator

# Load environment variables FIRST
from dotenv import load_dotenv
load_dotenv()

from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    File,
    Form,
    HTTPException,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.orm import Session

from backend.core.config import (
    ALLOWED_AUDIO_EXTENSIONS,
    CORS_ORIGINS,
    DATA_DIR,
    DOWNLOADS_DIR,
)
from backend.core.database import get_db_session, init_db
from backend.models.schemas import (
    ExportRequest,
    SegmentResponse,
    SpeakerColorRequest,
    SpeakerMappingResponse,
    SpeakerRenameRequest,
    TaskStatusResponse,
    TranscriptionListResponse,
    TranscriptionRequest,
    TranscriptionResponse,
    UploadResponse,
)
from backend.models.transcription import Segment, SpeakerMapping, Transcription
from backend.services.tasks import get_task_manager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="DiaTrans API",
    description="Local transcription and speaker diarization API",
    version="1.0.0",
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize database on startup."""
    init_db()
    logger.info("DiaTrans API started")


# Health check
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "diatrans"}


# File upload and transcription start
@app.post("/api/transcribe", response_model=UploadResponse)
async def transcribe(
    file: UploadFile = File(...),
    language: str = Form(default="auto"),
):
    """
    Upload an audio file and start transcription.

    Returns a task_id for tracking progress.
    """
    # Validate file extension
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in ALLOWED_AUDIO_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {', '.join(ALLOWED_AUDIO_EXTENSIONS)}"
        )

    # Save uploaded file
    safe_filename = Path(file.filename).name or f"audio_{file_ext[1:]}"
    audio_path = DOWNLOADS_DIR / f"{safe_filename}"

    try:
        with open(audio_path, "wb") as f:
            content = await file.read()
            f.write(content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {e}")

    # Submit transcription task
    task_manager = get_task_manager()
    task_id = task_manager.submit_task(
        audio_path=audio_path,
        filename=safe_filename,
        language=language,
    )

    return UploadResponse(
        task_id=task_id,
        filename=safe_filename,
        message="Transcription started",
    )


# Task status check
@app.get("/api/tasks/{task_id}", response_model=TaskStatusResponse)
async def get_task_status(task_id: str):
    """Get the status of a transcription task."""
    task_manager = get_task_manager()
    task_status = task_manager.get_task_status(task_id)

    if task_status is None:
        raise HTTPException(status_code=404, detail="Task not found")

    return TaskStatusResponse(
        task_id=task_status.task_id,
        status=task_status.status,
        progress=task_status.progress,
        message=task_status.message,
        transcription_id=task_status.transcription_id,
        error=task_status.error,
    )


# List all transcriptions
@app.get("/api/transcriptions", response_model=TranscriptionListResponse)
async def list_transcriptions(
    db: Session = Depends(get_db_session),
):
    """Get all transcriptions."""
    transcriptions = db.query(Transcription).order_by(Transcription.created_at.desc()).all()

    result = []
    for t in transcriptions:
        # Get segments with speaker info
        segments_data = db.query(Segment).filter(
            Segment.transcription_id == t.id
        ).order_by(Segment.start).all()

        # Get speaker mappings
        mappings = {
            m.speaker_id: m
            for m in db.query(SpeakerMapping).filter(
                SpeakerMapping.transcription_id == t.id
            ).all()
        }

        segments = []
        speakers = set()

        for seg in segments_data:
            mapping = mappings.get(seg.speaker_id)
            speaker_name = mapping.display_name if mapping else seg.speaker_id
            speaker_color = mapping.color if mapping else "#999999"
            speakers.add(seg.speaker_id)

            segments.append(SegmentResponse(
                id=seg.id,
                start=seg.start,
                end=seg.end,
                speaker_id=seg.speaker_id,
                speaker_name=speaker_name,
                speaker_color=speaker_color,
                text=seg.text,
            ))

        # Build speaker list
        speaker_list = []
        for speaker_id in sorted(speakers):
            mapping = mappings.get(speaker_id)
            if mapping:
                speaker_list.append(SpeakerMappingResponse(
                    speaker_id=speaker_id,
                    display_name=mapping.display_name,
                    color=mapping.color,
                    segment_count=db.query(Segment).filter(
                        Segment.transcription_id == t.id,
                        Segment.speaker_id == speaker_id,
                    ).count(),
                    total_duration=sum(
                        s.end - s.start
                        for s in db.query(Segment).filter(
                            Segment.transcription_id == t.id,
                            Segment.speaker_id == speaker_id,
                        ).all()
                    ),
                ))

        result.append(TranscriptionResponse(
            id=t.id,
            filename=t.filename,
            duration=t.duration,
            status=t.status,
            language=t.language,
            text=t.text,
            segments=segments,
            speakers=speaker_list,
            created_at=t.created_at,
        ))

    return TranscriptionListResponse(
        transcriptions=result,
        total=len(result),
    )


# Get single transcription
@app.get("/api/transcriptions/{transcription_id}", response_model=TranscriptionResponse)
async def get_transcription(
    transcription_id: int,
    db: Session = Depends(get_db_session),
):
    """Get a single transcription by ID."""
    transcription = db.query(Transcription).filter(
        Transcription.id == transcription_id
    ).first()

    if not transcription:
        raise HTTPException(status_code=404, detail="Transcription not found")

    # Get segments with speaker info
    segments_data = db.query(Segment).filter(
        Segment.transcription_id == transcription.id
    ).order_by(Segment.start).all()

    # Get speaker mappings
    mappings = {
        m.speaker_id: m
        for m in db.query(SpeakerMapping).filter(
            SpeakerMapping.transcription_id == transcription.id
        ).all()
    }

    segments = []
    speakers = set()

    for seg in segments_data:
        mapping = mappings.get(seg.speaker_id)
        speaker_name = mapping.display_name if mapping else seg.speaker_id
        speaker_color = mapping.color if mapping else "#999999"
        speakers.add(seg.speaker_id)

        segments.append(SegmentResponse(
            id=seg.id,
            start=seg.start,
            end=seg.end,
            speaker_id=seg.speaker_id,
            speaker_name=speaker_name,
            speaker_color=speaker_color,
            text=seg.text,
        ))

    # Build speaker list
    speaker_list = []
    for speaker_id in sorted(speakers):
        mapping = mappings.get(speaker_id)
        if mapping:
            speaker_list.append(SpeakerMappingResponse(
                speaker_id=speaker_id,
                display_name=mapping.display_name,
                color=mapping.color,
                segment_count=db.query(Segment).filter(
                    Segment.transcription_id == transcription.id,
                    Segment.speaker_id == speaker_id,
                ).count(),
                total_duration=sum(
                    s.end - s.start
                    for s in db.query(Segment).filter(
                        Segment.transcription_id == transcription.id,
                        Segment.speaker_id == speaker_id,
                    ).all()
                ),
            ))

    return TranscriptionResponse(
        id=transcription.id,
        filename=transcription.filename,
        duration=transcription.duration,
        status=transcription.status,
        language=transcription.language,
        text=transcription.text,
        segments=segments,
        speakers=speaker_list,
        created_at=transcription.created_at,
    )


# Rename speaker
@app.put("/api/transcriptions/{transcription_id}/speakers/rename")
async def rename_speaker(
    transcription_id: int,
    request: SpeakerRenameRequest,
    db: Session = Depends(get_db_session),
):
    """Rename a speaker in a transcription."""
    transcription = db.query(Transcription).filter(
        Transcription.id == transcription_id
    ).first()

    if not transcription:
        raise HTTPException(status_code=404, detail="Transcription not found")

    mapping = db.query(SpeakerMapping).filter(
        SpeakerMapping.transcription_id == transcription_id,
        SpeakerMapping.speaker_id == request.speaker_id,
    ).first()

    if mapping:
        mapping.display_name = request.new_name
    else:
        # Create new mapping
        from backend.core.config import DEFAULT_SPEAKER_COLORS
        mapping = SpeakerMapping(
            transcription_id=transcription_id,
            speaker_id=request.speaker_id,
            display_name=request.new_name,
            color=DEFAULT_SPEAKER_COLORS[0],
        )
        db.add(mapping)

    db.commit()
    return {"message": "Speaker renamed", "speaker_id": request.speaker_id, "new_name": request.new_name}


# Change speaker color
@app.put("/api/transcriptions/{transcription_id}/speakers/color")
async def change_speaker_color(
    transcription_id: int,
    request: SpeakerColorRequest,
    db: Session = Depends(get_db_session),
):
    """Change the color of a speaker."""
    transcription = db.query(Transcription).filter(
        Transcription.id == transcription_id
    ).first()

    if not transcription:
        raise HTTPException(status_code=404, detail="Transcription not found")

    mapping = db.query(SpeakerMapping).filter(
        SpeakerMapping.transcription_id == transcription_id,
        SpeakerMapping.speaker_id == request.speaker_id,
    ).first()

    if mapping:
        mapping.color = request.new_color
        db.commit()
        return {"message": "Color updated", "speaker_id": request.speaker_id, "new_color": request.new_color}
    else:
        raise HTTPException(status_code=404, detail="Speaker mapping not found")


# Export transcription
@app.post("/api/transcriptions/{transcription_id}/export")
async def export_transcription(
    transcription_id: int,
    request: ExportRequest,
    db: Session = Depends(get_db_session),
):
    """Export transcription in various formats."""
    transcription = db.query(Transcription).filter(
        Transcription.id == transcription_id
    ).first()

    if not transcription:
        raise HTTPException(status_code=404, detail="Transcription not found")

    # Get segments with speaker info
    segments_data = db.query(Segment).filter(
        Segment.transcription_id == transcription.id
    ).order_by(Segment.start).all()

    # Get speaker mappings
    mappings = {
        m.speaker_id: m
        for m in db.query(SpeakerMapping).filter(
            SpeakerMapping.transcription_id == transcription.id
        ).all()
    }

    if request.format == "json":
        data = {
            "filename": transcription.filename,
            "duration": transcription.duration,
            "language": transcription.language,
            "segments": [
                {
                    "start": seg.start,
                    "end": seg.end,
                    "speaker": seg.speaker_id,
                    "speaker_name": mappings.get(seg.speaker_id).display_name if mappings.get(seg.speaker_id) else seg.speaker_id,
                    "text": seg.text,
                }
                for seg in segments_data
            ]
        }
        return StreamingResponse(
            _iter_json(data),
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="{transcription.filename}.json"'}
        )

    elif request.format == "txt":
        lines = []
        for seg in segments_data:
            speaker = mappings.get(seg.speaker_id)
            speaker_name = speaker.display_name if speaker else seg.speaker_id

            if request.include_speakers:
                timestamp = f"[{format_time(seg.start)} - {format_time(seg.end)}] " if request.include_timestamps else ""
                lines.append(f"{speaker_name}: {timestamp}{seg.text}")
            else:
                lines.append(seg.text)

        content = "\n\n".join(lines)

        return StreamingResponse(
            _iter_text(content),
            media_type="text/plain",
            headers={"Content-Disposition": f'attachment; filename="{transcription.filename}.txt"'}
        )

    elif request.format == "srt":
        srt_content = generate_srt(segments_data, mappings, request.include_speakers)
        return StreamingResponse(
            _iter_text(srt_content),
            media_type="text/plain",
            headers={"Content-Disposition": f'attachment; filename="{transcription.filename}.srt"'}
        )

    elif request.format == "csv":
        import csv
        import io

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Start", "End", "Speaker", "Text"])

        for seg in segments_data:
            speaker = mappings.get(seg.speaker_id)
            speaker_name = speaker.display_name if speaker else seg.speaker_id
            writer.writerow([
                format_time(seg.start) if request.include_timestamps else seg.start,
                format_time(seg.end) if request.include_timestamps else seg.end,
                speaker_name if request.include_speakers else "",
                seg.text,
            ])

        return StreamingResponse(
            _iter_text(output.getvalue()),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{transcription.filename}.csv"'}
        )

    else:
        raise HTTPException(status_code=400, detail=f"Unsupported format: {request.format}")


# Delete transcription
@app.delete("/api/transcriptions/{transcription_id}")
async def delete_transcription(
    transcription_id: int,
    db: Session = Depends(get_db_session),
):
    """Delete a transcription."""
    transcription = db.query(Transcription).filter(
        Transcription.id == transcription_id
    ).first()

    if not transcription:
        raise HTTPException(status_code=404, detail="Transcription not found")

    db.delete(transcription)
    db.commit()

    return {"message": "Transcription deleted"}


# Get audio file
@app.get("/api/transcriptions/{transcription_id}/audio")
async def get_audio(
    transcription_id: int,
    db: Session = Depends(get_db_session),
):
    """Get the original audio file for a transcription."""
    transcription = db.query(Transcription).filter(
        Transcription.id == transcription_id
    ).first()

    if not transcription:
        raise HTTPException(status_code=404, detail="Transcription not found")

    audio_path = Path(transcription.file_path)
    if not audio_path.exists():
        raise HTTPException(status_code=404, detail="Audio file not found")

    return FileResponse(
        audio_path,
        media_type="audio/mpeg",
        filename=transcription.filename,
    )


# Helper functions
def format_time(seconds: float) -> str:
    """Format seconds as mm:ss."""
    mins = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{mins:02d}:{secs:02d}"


def generate_srt(segments: list[Segment], mappings: dict, include_speakers: bool) -> str:
    """Generate SRT subtitle format."""
    lines = []
    for i, seg in enumerate(segments, 1):
        speaker = mappings.get(seg.speaker_id)
        speaker_name = speaker.display_name if speaker else seg.speaker_id

        # SRT timestamp format: 00:00:00,000 --> 00:00:05,000
        start_srt = format_srt_time(seg.start)
        end_srt = format_srt_time(seg.end)

        text = seg.text
        if include_speakers:
            text = f"{speaker_name}: {text}"

        lines.append(f"{i}")
        lines.append(f"{start_srt} --> {end_srt}")
        lines.append(text)
        lines.append("")

    return "\n".join(lines)


def format_srt_time(seconds: float) -> str:
    """Format seconds as SRT timestamp: 00:00:00,000"""
    hours = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    return f"{hours:02d}:{mins:02d}:{secs:02d},{millis:03d}"


def _iter_text(text: str) -> Iterator[str]:
    """Iterate over text for streaming response."""
    yield text


def _iter_json(data: dict) -> Iterator[str]:
    """Iterate over JSON for streaming response."""
    yield json.dumps(data, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
