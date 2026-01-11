// Active task progress indicator
import { useStore } from '@/store';

export function TaskProgress() {
  const { tasks } = useStore();
  const activeTasks = Array.from(tasks.values()).filter(
    (t) => t.status === 'pending' || t.status === 'processing'
  );

  if (activeTasks.length === 0) {
    return null;
  }

  return (
    <div className="fixed bottom-6 right-6 z-50 max-w-sm w-full">
      <div className="bg-white dark:bg-gray-800 rounded-xl shadow-lg border border-gray-200 dark:border-gray-700 overflow-hidden">
        <div className="px-4 py-3 bg-gradient-to-r from-blue-600 to-blue-500 text-white">
          <div className="flex items-center gap-3">
            <div className="animate-spin">
              <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24">
                <circle
                  className="opacity-25"
                  cx="12"
                  cy="12"
                  r="10"
                  stroke="currentColor"
                  strokeWidth="4"
                />
                <path
                  className="opacity-75"
                  fill="currentColor"
                  d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                />
              </svg>
            </div>
            <div className="flex-1">
              <p className="font-medium text-sm">
                {activeTasks.length === 1
                  ? 'Transkription läuft...'
                  : `${activeTasks.length} Transkriptionen laufen...`}
              </p>
            </div>
          </div>
        </div>

        <div className="p-4 space-y-3 max-h-48 overflow-y-auto">
          {activeTasks.map((task) => (
            <div key={task.task_id} className="space-y-2">
              <div className="flex justify-between text-xs">
                <span className="text-gray-600 dark:text-gray-400">{task.message}</span>
                <span className="text-gray-500 dark:text-gray-500">
                  {Math.round(task.progress * 100)}%
                </span>
              </div>
              <div className="h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                <div
                  className="h-full bg-blue-600 transition-all duration-300 ease-out"
                  style={{ width: `${task.progress * 100}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
