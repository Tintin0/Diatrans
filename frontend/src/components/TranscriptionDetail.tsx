// Detailed view of a single transcription
import { useCallback, useRef, useState } from 'react';
import { formatTime } from '@/services/api';
import { useStore } from '@/store';

export function TranscriptionDetail() {
  const { activeTranscription, renameSpeaker, changeSpeakerColor } = useStore();
  const [editingSpeaker, setEditingSpeaker] = useState<string | null>(null);
  const [editingColor, setEditingColor] = useState<string | null>(null);
  const [newName, setNewName] = useState('');
  const audioRef = useRef<HTMLAudioElement>(null);

  if (!activeTranscription) {
    return (
      <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 p-8 text-center">
        <svg
          className="mx-auto h-16 w-16 text-gray-400 mb-4"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
          />
        </svg>
        <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-2">
          Keine Transkription ausgewählt
        </h3>
        <p className="text-gray-500 dark:text-gray-400">
          Wähle eine Transkription aus der Liste aus.
        </p>
      </div>
    );
  }

  const handleSegmentClick = (startTime: number) => {
    if (audioRef.current) {
      audioRef.current.currentTime = startTime;
      audioRef.current.play();
    }
  };

  const handleRename = async (speakerId: string) => {
    if (newName.trim()) {
      try {
        await renameSpeaker(activeTranscription.id, speakerId, newName.trim());
        setEditingSpeaker(null);
        setNewName('');
      } catch (error) {
        console.error('Rename failed:', error);
      }
    }
  };

  const handleColorChange = async (speakerId: string, color: string) => {
    try {
      await changeSpeakerColor(activeTranscription.id, speakerId, color);
      setEditingColor(null);
    } catch (error) {
      console.error('Color change failed:', error);
    }
  };

  const handleExport = async (format: string) => {
    const response = await fetch(`/api/transcriptions/${activeTranscription.id}/export`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        format,
        include_speakers: true,
        include_timestamps: true,
      }),
    });

    if (response.ok) {
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${activeTranscription.filename}.${format}`;
      a.click();
      URL.revokeObjectURL(url);
    }
  };

  return (
    <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700 overflow-hidden">
      {/* Header */}
      <div className="px-6 py-4 border-b border-gray-200 dark:border-gray-700 flex items-center justify-between">
        <div>
          <h2 className="text-xl font-semibold text-gray-900 dark:text-white">
            {activeTranscription.filename}
          </h2>
          <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
            {formatTime(activeTranscription.duration)} • {activeTranscription.segments.length} Segmente
          </p>
        </div>

        <div className="flex gap-2">
          <button
            onClick={() => handleExport('txt')}
            className="px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
          >
            Export TXT
          </button>
          <button
            onClick={() => handleExport('srt')}
            className="px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
          >
            Export SRT
          </button>
          <button
            onClick={() => handleExport('json')}
            className="px-4 py-2 text-sm font-medium text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
          >
            Export JSON
          </button>
        </div>
      </div>

      {/* Audio Player */}
      <div className="px-6 py-4 bg-gray-50 dark:bg-gray-900/50 border-b border-gray-200 dark:border-gray-700">
        <audio
          ref={audioRef}
          src={`/api/transcriptions/${activeTranscription.id}/audio`}
          controls
          className="w-full"
        />
      </div>

      {/* Speakers */}
      <div className="px-6 py-4 border-b border-gray-200 dark:border-gray-700">
        <h3 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-3">Sprecher</h3>
        <div className="flex flex-wrap gap-3">
          {activeTranscription.speakers.map((speaker) => (
            <div key={speaker.speaker_id} className="flex items-center gap-2">
              {editingColor === speaker.speaker_id ? (
                <div className="flex items-center gap-2">
                  {['#3b82f6', '#ef4444', '#22c55e', '#f59e0b', '#8b5cf6', '#ec4899', '#14b8a6', '#f97316'].map((color) => (
                    <button
                      key={color}
                      onClick={() => handleColorChange(speaker.speaker_id, color)}
                      className={`w-6 h-6 rounded-full border-2 ${
                        speaker.color === color ? 'border-gray-900 dark:border-white' : 'border-gray-300'
                      }`}
                      style={{ backgroundColor: color }}
                    />
                  ))}
                  <button
                    onClick={() => setEditingColor(null)}
                    className="ml-2 text-xs text-gray-500 hover:text-gray-700"
                  >
                    ✕
                  </button>
                </div>
              ) : editingSpeaker === speaker.speaker_id ? (
                <div className="flex items-center gap-2">
                  <input
                    type="text"
                    value={newName}
                    onChange={(e) => setNewName(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && handleRename(speaker.speaker_id)}
                    className="px-2 py-1 text-sm border border-gray-300 dark:border-gray-600 rounded bg-white dark:bg-gray-700 text-gray-900 dark:text-white"
                    autoFocus
                  />
                  <button
                    onClick={() => handleRename(speaker.speaker_id)}
                    className="p-1 text-green-600 hover:bg-green-50 rounded"
                  >
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                    </svg>
                  </button>
                  <button
                    onClick={() => {
                      setEditingSpeaker(null);
                      setNewName('');
                    }}
                    className="p-1 text-gray-400 hover:text-gray-600"
                  >
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                    </svg>
                  </button>
                </div>
              ) : (
                <button
                  onClick={() => {
                    setEditingSpeaker(speaker.speaker_id);
                    setNewName(speaker.display_name);
                  }}
                  className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full text-sm font-medium hover:ring-2 hover:ring-offset-2 dark:hover:ring-offset-gray-800 transition-all"
                  style={{
                    backgroundColor: speaker.color + '20',
                    color: speaker.color,
                    ringColor: speaker.color,
                  }}
                >
                  <span
                    className="w-3 h-3 rounded-full"
                    style={{ backgroundColor: speaker.color }}
                  />
                  {speaker.display_name}
                  <svg className="w-3 h-3 opacity-60" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15.232 5.232l3.536 3.536m-2.036-5.036a2.5 2.5 0 113.536 3.536L6.5 21.036H3v-3.572L16.732 3.732z" />
                  </svg>
                </button>
              )}
              <button
                onClick={() => setEditingColor(speaker.speaker_id)}
                className="p-1 text-gray-400 hover:text-gray-600 dark:hover:text-gray-300"
                title="Farbe ändern"
              >
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 21a4 4 0 01-4-4V5a2 2 0 012-2h4a2 2 0 012 2v12a4 4 0 01-4 4zm0 0h12a2 2 0 002-2v-4a2 2 0 00-2-2h-2.343M11 7.343l1.657-1.657a2 2 0 012.828 0l2.829 2.829a2 2 0 010 2.828l-8.486 8.485M7 17h.01" />
                </svg>
              </button>
            </div>
          ))}
        </div>
      </div>

      {/* Segments */}
      <div className="px-6 py-4 max-h-[500px] overflow-y-auto">
        <div className="space-y-4">
          {activeTranscription.segments.map((segment) => {
            const speaker = activeTranscription.speakers.find(
              (s) => s.speaker_id === segment.speaker_id
            );
            const color = speaker?.color || '#999999';

            return (
              <div
                key={segment.id}
                onClick={() => handleSegmentClick(segment.start)}
                className="group relative p-4 rounded-lg border-l-4 hover:bg-gray-50 dark:hover:bg-gray-700/30 cursor-pointer transition-colors"
                style={{ borderLeftColor: color }}
              >
                <div className="flex items-start justify-between mb-2">
                  <span
                    className="text-xs font-semibold px-2 py-1 rounded"
                    style={{
                      backgroundColor: color + '20',
                      color: color,
                    }}
                  >
                    {speaker?.display_name || segment.speaker_id}
                  </span>
                  <span className="text-xs text-gray-400">
                    {formatTime(segment.start)} - {formatTime(segment.end)}
                  </span>
                </div>
                <p className="text-gray-800 dark:text-gray-200">{segment.text}</p>

                {/* Play indicator on hover */}
                <div className="absolute right-4 top-1/2 -translate-y-1/2 opacity-0 group-hover:opacity-100 transition-opacity">
                  <div className="w-10 h-10 rounded-full bg-blue-600 text-white flex items-center justify-center">
                    <svg className="w-5 h-5 ml-0.5" fill="currentColor" viewBox="0 0 24 24">
                      <path d="M8 5v14l11-7z" />
                    </svg>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
