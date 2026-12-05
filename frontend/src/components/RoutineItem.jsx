import { AlertCircle, CheckCircle2, Clock } from 'lucide-react';

const statusStyles = {
  done: 'border-emerald-200 bg-emerald-50',
  missed: 'border-red-200 bg-red-50',
  pending: 'border-slate-200 bg-white',
};

const titleStyles = {
  done: 'text-emerald-900',
  missed: 'text-red-900',
  pending: 'text-slate-900',
};

export default function RoutineItem({ routine, onComplete, busy = false }) {
  const status = routine?.status || 'pending';
  const isDone = status === 'done';
  const isMissed = status === 'missed';

  return (
    <li
      className={`flex flex-wrap items-center justify-between gap-3 rounded-2xl border p-4 ${
        statusStyles[status] || statusStyles.pending
      }`}
    >
      <div className="flex items-start gap-3">
        {isDone ? (
          <CheckCircle2 className="mt-0.5 h-6 w-6 text-emerald-600" aria-hidden="true" />
        ) : isMissed ? (
          <AlertCircle className="mt-0.5 h-6 w-6 text-red-600" aria-hidden="true" />
        ) : (
          <Clock className="mt-0.5 h-6 w-6 text-slate-500" aria-hidden="true" />
        )}

        <div>
          <p className={`text-lg font-semibold ${titleStyles[status] || titleStyles.pending}`}>
            {routine.title}
          </p>
          <p className="text-base text-slate-600">
            {routine.time_of_day}
            {isDone ? ' · Done' : isMissed ? ' · Missed' : ''}
          </p>
        </div>
      </div>

      {!isDone && (
        <button
          type="button"
          onClick={() => onComplete?.(routine.id)}
          disabled={busy}
          className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-5 py-3 text-lg font-semibold text-white transition hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-60"
        >
          <CheckCircle2 className="h-5 w-5" aria-hidden="true" />
          I Did This ✓
        </button>
      )}
    </li>
  );
}
