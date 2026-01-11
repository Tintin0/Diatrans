// API Types matching the backend Pydantic schemas

export interface WordTimestamp {
  word: string;
  start: number;
  end: number;
}

export interface Segment {
  id: number;
  start: number;
  end: number;
  speaker_id: string;
  speaker_name: string;
  speaker_color: string;
  text: string;
}

export interface SpeakerMapping {
  speaker_id: string;
  display_name: string;
  color: string;
  segment_count: number;
  total_duration: number;
}

export interface Transcription {
  id: number;
  filename: string;
  duration: number;
  status: string;
  language: string | null;
  text: string;
  segments: Segment[];
  speakers: SpeakerMapping[];
  created_at: string;
}

export interface TaskStatus {
  task_id: string;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  progress: number;
  message: string;
  transcription_id: number | null;
  error: string | null;
  created_at: string;
  updated_at: string;
}

export interface UploadResponse {
  task_id: string;
  filename: string;
  message: string;
}

export interface TranscriptionListResponse {
  transcriptions: Transcription[];
  total: number;
}

// Form types
export interface SpeakerRenameRequest {
  speaker_id: string;
  new_name: string;
}

export interface SpeakerColorRequest {
  speaker_id: string;
  new_color: string;
}

export interface ExportRequest {
  format: 'txt' | 'srt' | 'json' | 'csv';
  include_speakers: boolean;
  include_timestamps: boolean;
}
