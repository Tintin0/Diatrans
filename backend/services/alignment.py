"""
Alignment service for combining transcription and diarization results.
Assigns speaker labels to transcribed text segments based on word timestamps.
"""
from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


class AlignmentService:
    """
    Service for aligning transcription segments with speaker diarization.
    Uses word-level timestamps for precise speaker assignment.
    """

    def align(
        self,
        transcription_segments: list[dict],
        diarization_segments: list[dict],
    ) -> list[dict]:
        """
        Align transcription with diarization to create speaker-labelled text segments.

        Args:
            transcription_segments: Whisper segments with words containing
                                   {start, end, text} and optional words list.
            diarization_segments: Pyannote segments with
                                  {speaker, start, end}.

        Returns:
            List of aligned segments with format:
                [
                    {
                        "start": 0.0,
                        "end": 5.2,
                        "speaker": "SPEAKER_00",
                        "text": "Hello world",
                        "words": [...]  # optional
                    },
                    ...
                ]
        """
        if not diarization_segments:
            # No diarization, assign anonymous speaker
            return [
                {
                    "start": seg["start"],
                    "end": seg["end"],
                    "speaker": "SPEAKER_00",
                    "text": seg["text"],
                    "words": seg.get("words", []),
                }
                for seg in transcription_segments
            ]

        # Build diarization lookup for efficient queries
        # Sort by start time for binary search
        sorted_diarization = sorted(diarization_segments, key=lambda x: x["start"])

        aligned_segments = []
        buffer = []  # Words waiting to be assigned

        for trans_seg in transcription_segments:
            words = trans_seg.get("words", [])

            if not words:
                # No word timestamps, use segment midpoint
                midpoint = (trans_seg["start"] + trans_seg["end"]) / 2
                speaker = self._find_speaker_at_time(midpoint, sorted_diarization)
                aligned_segments.append({
                    "start": trans_seg["start"],
                    "end": trans_seg["end"],
                    "speaker": speaker,
                    "text": trans_seg["text"],
                })
            else:
                # Word-level alignment
                current_speaker = None
                current_start = words[0]["start"]
                current_words = []

                for word in words:
                    word_midpoint = (word["start"] + word["end"]) / 2
                    speaker = self._find_speaker_at_time(word_midpoint, sorted_diarization)

                    if current_speaker is None:
                        current_speaker = speaker
                        current_words.append(word)
                    elif speaker == current_speaker:
                        current_words.append(word)
                    else:
                        # Speaker change, flush buffer
                        if current_words:
                            aligned_segments.append({
                                "start": current_start,
                                "end": current_words[-1]["end"],
                                "speaker": current_speaker,
                                "text": "".join(w["word"] for w in current_words).strip(),
                                "words": current_words.copy(),
                            })
                        current_speaker = speaker
                        current_start = word["start"]
                        current_words = [word]

                # Flush remaining words
                if current_words:
                    aligned_segments.append({
                        "start": current_start,
                        "end": current_words[-1]["end"],
                        "speaker": current_speaker,
                        "text": "".join(w["word"] for w in current_words).strip(),
                        "words": current_words.copy(),
                    })

        # Merge adjacent segments with same speaker
        merged_segments = self._merge_adjacent_same_speaker(aligned_segments)

        return merged_segments

    def _find_speaker_at_time(
        self,
        time: float,
        diarization_segments: list[dict],
    ) -> str:
        """
        Find which speaker is active at a given time.

        Uses the midpoint of each word for better accuracy at boundaries.

        Args:
            time: Time in seconds.
            diarization_segments: Sorted list of diarization segments.

        Returns:
            Speaker ID (e.g., "SPEAKER_00").
        """
        for seg in diarization_segments:
            if seg["start"] <= time <= seg["end"]:
                return seg["speaker"]

        # If not found, find the closest segment
        for seg in diarization_segments:
            if time < seg["start"]:
                return seg["speaker"]

        # Fallback to last segment
        return diarization_segments[-1]["speaker"] if diarization_segments else "SPEAKER_00"

    def _merge_adjacent_same_speaker(self, segments: list[dict]) -> list[dict]:
        """
        Merge consecutive segments that have the same speaker.

        Args:
            segments: List of aligned segments.

        Returns:
            List of merged segments.
        """
        if not segments:
            return []

        merged = [segments[0].copy()]

        for seg in segments[1:]:
            if seg["speaker"] == merged[-1]["speaker"]:
                # Merge with previous
                merged[-1]["end"] = seg["end"]
                merged[-1]["text"] += " " + seg["text"]
                merged[-1]["text"] = merged[-1]["text"].strip()

                # Merge word lists if present
                if "words" in merged[-1] and "words" in seg:
                    merged[-1]["words"].extend(seg.get("words", []))
            else:
                merged.append(seg.copy())

        return merged

    def create_speaker_mappings(
        self,
        aligned_segments: list[dict],
        colors: list[str] | None = None,
    ) -> dict[str, dict[str, Any]]:
        """
        Create speaker ID to display name mappings.

        Args:
            aligned_segments: List of aligned segments.
            colors: Optional list of hex colors to assign.

        Returns:
            Dict mapping speaker_id to {display_name, color, segment_count, duration}.
        """
        import itertools

        unique_speakers = sorted(set(s["speaker"] for s in aligned_segments))

        if colors is None:
            from backend.core.config import DEFAULT_SPEAKER_COLORS
            colors = DEFAULT_SPEAKER_COLORS

        # Cycle through colors if more speakers than colors
        color_cycle = itertools.cycle(colors)

        mappings = {}

        for speaker in unique_speakers:
            # Extract speaker number (e.g., "SPEAKER_00" -> 0)
            try:
                speaker_num = int(speaker.split("_")[1])
                display_name = f"Sprecher {speaker_num + 1}"
            except (IndexError, ValueError):
                display_name = speaker

            # Calculate segment count and total duration
            speaker_segments = [s for s in aligned_segments if s["speaker"] == speaker]
            total_duration = sum(s["end"] - s["start"] for s in speaker_segments)

            mappings[speaker] = {
                "display_name": display_name,
                "color": next(color_cycle),
                "segment_count": len(speaker_segments),
                "total_duration": total_duration,
            }

        return mappings


# Singleton instance
_alignment_service = None


def get_alignment_service() -> AlignmentService:
    """Get or create the alignment service singleton."""
    global _alignment_service
    if _alignment_service is None:
        _alignment_service = AlignmentService()
    return _alignment_service
