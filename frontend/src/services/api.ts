// API service for DiaTrans backend
import type {
  ExportRequest,
  Segment,
  SpeakerColorRequest,
  SpeakerMapping,
  SpeakerRenameRequest,
  TaskStatus,
  Transcription,
  UploadResponse,
} from '@/types';

const API_BASE = '/api';

async function request<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const url = `${API_BASE}${endpoint}`;

  const response = await fetch(url, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
    throw new Error(error.detail || error.error || 'Request failed');
  }

  return response.json();
}

async function uploadFile(file: File, language: string = 'auto'): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('language', language);

  const response = await fetch(`${API_BASE}/transcribe`, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Upload failed' }));
    throw new Error(error.detail || 'Upload failed');
  }

  return response.json();
}

export const api = {
  // Health check
  healthCheck: () => request<{ status: string; service: string }>('/health'),

  // Upload and transcribe
  transcribe: (file: File, language?: string) => uploadFile(file, language),

  // Task status
  getTaskStatus: (taskId: string) =>
    request<TaskStatus>(`/tasks/${taskId}`),

  // Transcriptions
  listTranscriptions: () =>
    request<{ transcriptions: Transcription[]; total: number }>('/transcriptions'),

  getTranscription: (id: number) =>
    request<Transcription>(`/transcriptions/${id}`),

  deleteTranscription: (id: number) =>
    request<{ message: string }>(`/transcriptions/${id}`, { method: 'DELETE' }),

  // Speaker management
  renameSpeaker: (transcriptionId: number, data: SpeakerRenameRequest) =>
    request<{ message: string; speaker_id: string; new_name: string }>(
      `/transcriptions/${transcriptionId}/speakers/rename`,
      {
        method: 'PUT',
        body: JSON.stringify(data),
      }
    ),

  changeSpeakerColor: (transcriptionId: number, data: SpeakerColorRequest) =>
    request<{ message: string; speaker_id: string; new_color: string }>(
      `/transcriptions/${transcriptionId}/speakers/color`,
      {
        method: 'PUT',
        body: JSON.stringify(data),
      }
    ),

  // Export
  exportTranscription: (transcriptionId: number, data: ExportRequest) => {
    const params = new URLSearchParams({
      format: data.format,
      include_speakers: String(data.include_speakers),
      include_timestamps: String(data.include_timestamps),
    });

    return fetch(`${API_BASE}/transcriptions/${transcriptionId}/export?${params}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
    });
  },

  // Audio
  getAudioUrl: (transcriptionId: number) => `${API_BASE}/transcriptions/${transcriptionId}/audio`,
};

// Polling utility for task status
export function pollTaskStatus(
  taskId: string,
  onUpdate: (status: TaskStatus) => void,
  interval: number = 1000
): () => void {
  let cancelled = false;

  async function poll() {
    if (cancelled) return;

    try {
      const status = await api.getTaskStatus(taskId);
      onUpdate(status);

      if (status.status === 'completed' || status.status === 'failed') {
        cancelled = true;
        return;
      }
    } catch (error) {
      console.error('Polling error:', error);
    }

    if (!cancelled) {
      setTimeout(poll, interval);
    }
  }

  poll();

  return () => {
    cancelled = true;
  };
}

// Format utilities
export function formatTime(seconds: number): string {
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
}

export function formatDuration(seconds: number): string {
  const hours = Math.floor(seconds / 3600);
  const mins = Math.floor((seconds % 3600) / 60);
  const secs = Math.floor(seconds % 60);

  if (hours > 0) {
    return `${hours}h ${mins}m`;
  }
  return `${mins}m ${secs}s`;
}
