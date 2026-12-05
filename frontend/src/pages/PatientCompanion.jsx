import { useCallback, useEffect, useState } from 'react';
import { completeRoutine, getRoutines } from '../services/api';
import RoutineItem from '../components/RoutineItem.jsx';

export default function PatientCompanion() {
  const [routines, setRoutines] = useState([]);
  const [busyId, setBusyId] = useState(null);
  const [error, setError] = useState('');

  const loadRoutines = useCallback(async () => {
    try {
      setRoutines(await getRoutines());
      setError('');
    } catch (err) {
      setError('Could not load your routine right now.');
      console.error('[companion] load routines failed', err);
    }
  }, []);

  useEffect(() => {
    loadRoutines();
  }, [loadRoutines]);

  async function handleComplete(id) {
    setBusyId(id);
    try {
      const updated = await completeRoutine(id);
      setRoutines((current) =>
        current.map((routine) => (routine.id === updated.id ? updated : routine))
      );
    } catch (err) {
      setError('That did not save. Please try again.');
      console.error('[companion] complete routine failed', err);
    } finally {
      setBusyId(null);
    }
  }

  return (
    <section className="space-y-6">
      <div className="space-y-2">
        <h1 className="text-3xl font-bold">Hello, Raghavendra</h1>
        <p className="text-lg text-slate-700">
          Ask me about your people, places, or today&apos;s routine.
        </p>
      </div>

      <div className="space-y-3">
        <h2 className="text-2xl font-semibold">Today&apos;s routine</h2>

        {error && (
          <p className="rounded-xl bg-red-50 px-4 py-3 text-base text-red-800">{error}</p>
        )}

        {routines.length === 0 && !error ? (
          <p className="text-base text-slate-600">No routines for today yet.</p>
        ) : (
          <ul className="space-y-3">
            {routines.map((routine) => (
              <RoutineItem
                key={routine.id}
                routine={routine}
                onComplete={handleComplete}
                busy={busyId === routine.id}
              />
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}
