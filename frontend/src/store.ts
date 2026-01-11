// Global state store using Zustand
import { create } from 'zustand';
import type { TaskStatus, Transcription } from '@/types';
import { api, pollTaskStatus } from '@/services/api';

interface TranscriptionStore {
  // State
  transcriptions: Transcription[];
  activeTranscription: Transcription | null;
  tasks: Map<string, TaskStatus>;
  isLoading: boolean;
  error: string | null;

  // Actions
  loadTranscriptions: () => Promise<void>;
  setActiveTranscription: (transcription: Transcription | null) => void;
  addTask: (taskId: string, status: TaskStatus) => void;
  updateTask: (taskId: string, status: TaskStatus) => void;
  removeTask: (taskId: string) => void;
  refreshTranscription: (id: number) => Promise<void>;
  deleteTranscription: (id: number) => Promise<void>;
  renameSpeaker: (transcriptionId: number, speakerId: string, newName: string) => Promise<void>;
  changeSpeakerColor: (transcriptionId: number, speakerId: string, newColor: string) => Promise<void>;
  clearError: () => void;
}

export const useStore = create<TranscriptionStore>((set, get) => ({
  // Initial state
  transcriptions: [],
  activeTranscription: null,
  tasks: new Map(),
  isLoading: false,
  error: null,

  // Load all transcriptions
  loadTranscriptions: async () => {
    set({ isLoading: true, error: null });
    try {
      const response = await api.listTranscriptions();
      set({ transcriptions: response.transcriptions, isLoading: false });
    } catch (error) {
      set({
        error: error instanceof Error ? error.message : 'Failed to load transcriptions',
        isLoading: false,
      });
    }
  },

  // Set active transcription
  setActiveTranscription: (transcription) => {
    set({ activeTranscription: transcription });
  },

  // Add a new task
  addTask: (taskId, status) => {
    set((state) => {
      const tasks = new Map(state.tasks);
      tasks.set(taskId, status);
      return { tasks };
    });
  },

  // Update task status
  updateTask: (taskId, status) => {
    set((state) => {
      const tasks = new Map(state.tasks);
      tasks.set(taskId, status);
      return { tasks };
    });
  },

  // Remove completed/failed task
  removeTask: (taskId) => {
    set((state) => {
      const tasks = new Map(state.tasks);
      tasks.delete(taskId);
      return { tasks };
    });
  },

  // Refresh a single transcription
  refreshTranscription: async (id) => {
    try {
      const transcription = await api.getTranscription(id);
      set((state) => ({
        transcriptions: state.transcriptions.map((t) =>
          t.id === id ? transcription : t
        ),
        activeTranscription:
          state.activeTranscription?.id === id ? transcription : state.activeTranscription,
      }));
    } catch (error) {
      console.error('Failed to refresh transcription:', error);
    }
  },

  // Delete a transcription
  deleteTranscription: async (id) => {
    try {
      await api.deleteTranscription(id);
      set((state) => ({
        transcriptions: state.transcriptions.filter((t) => t.id !== id),
        activeTranscription:
          state.activeTranscription?.id === id ? null : state.activeTranscription,
      }));
    } catch (error) {
      set({
        error: error instanceof Error ? error.message : 'Failed to delete transcription',
      });
    }
  },

  // Rename a speaker
  renameSpeaker: async (transcriptionId, speakerId, newName) => {
    try {
      await api.renameSpeaker(transcriptionId, { speaker_id: speakerId, new_name: newName });
      await get().refreshTranscription(transcriptionId);
    } catch (error) {
      set({
        error: error instanceof Error ? error.message : 'Failed to rename speaker',
      });
      throw error;
    }
  },

  // Change speaker color
  changeSpeakerColor: async (transcriptionId, speakerId, newColor) => {
    try {
      await api.changeSpeakerColor(transcriptionId, { speaker_id: speakerId, new_color: newColor });
      await get().refreshTranscription(transcriptionId);
    } catch (error) {
      set({
        error: error instanceof Error ? error.message : 'Failed to change speaker color',
      });
      throw error;
    }
  },

  // Clear error
  clearError: () => set({ error: null }),
}));

// Hook for starting a transcription with polling
export function useTranscription() {
  const { addTask, updateTask, removeTask, loadTranscriptions } = useStore();

  const startTranscription = async (file: File, language: string = 'auto') => {
    try {
      const response = await api.transcribe(file, language);
      addTask(response.task_id, {
        task_id: response.task_id,
        status: 'pending',
        progress: 0,
        message: 'Transcription started',
        transcription_id: null,
        error: null,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      });

      // Start polling
      const stopPolling = pollTaskStatus(response.task_id, (status) => {
        updateTask(response.task_id, status);

        if (status.status === 'completed') {
          removeTask(response.task_id);
          loadTranscriptions(); // Refresh the list
          stopPolling();
        } else if (status.status === 'failed') {
          removeTask(response.task_id);
          stopPolling();
        }
      });

      return response.task_id;
    } catch (error) {
      throw error;
    }
  };

  return { startTranscription };
}
