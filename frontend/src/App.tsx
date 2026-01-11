// Main App component
import { useEffect } from 'react';
import { UploadCard } from '@/components/UploadCard';
import { TranscriptionList } from '@/components/TranscriptionList';
import { TranscriptionDetail } from '@/components/TranscriptionDetail';
import { TaskProgress } from '@/components/TaskProgress';
import { useStore } from '@/store';

function App() {
  const { loadTranscriptions, activeTranscription, setActiveTranscription } = useStore();

  useEffect(() => {
    loadTranscriptions();
  }, [loadTranscriptions]);

  return (
    <div className="min-h-screen bg-gray-100 dark:bg-gray-900">
      {/* Header */}
      <header className="bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-gradient-to-br from-blue-600 to-blue-500 rounded-xl flex items-center justify-center">
              <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
              </svg>
            </div>
            <div>
              <h1 className="text-xl font-bold text-gray-900 dark:text-white">DiaTrans</h1>
              <p className="text-sm text-gray-500 dark:text-gray-400">
                Lokale Transkription & Sprecher-Diarisation
              </p>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left Column */}
          <div className="lg:col-span-1 space-y-6">
            <UploadCard />
            <TranscriptionList />
          </div>

          {/* Right Column - Detail View */}
          <div className="lg:col-span-2">
            <TranscriptionDetail />
          </div>
        </div>
      </main>

      {/* Task Progress Overlay */}
      <TaskProgress />
    </div>
  );
}

export default App;
