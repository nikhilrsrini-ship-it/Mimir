import { mockApi } from '../mock/data';

// window.location.hostname keeps phones on the LAN pointed at the laptop that
// served the app, e.g. http://192.168.1.7:5173 calls http://192.168.1.7:8000
export const API_BASE = `http://${window.location.hostname}:8000`;

// Flip to true to demo without the FastAPI backend. When it is false but the
// backend is unreachable, each call falls back to the matching mock handler.
export const USE_MOCK = false;

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
  });

  if (!response.ok) {
    const detail = await response.text().catch(() => '');
    throw new Error(
      `${options.method || 'GET'} ${path} failed (${response.status})${
        detail ? `: ${detail}` : ''
      }`
    );
  }

  if (response.status === 204) return null;
  return response.json();
}

async function call(mockHandler, path, options) {
  if (USE_MOCK) return mockHandler();

  try {
    return await request(path, options);
  } catch (error) {
    console.warn(
      `[api] Backend unavailable for ${path} — using local mock data.`,
      error.message
    );
    return mockHandler();
  }
}

const post = (body) => ({
  method: 'POST',
  body: JSON.stringify(body ?? {}),
});

const patch = (body) => ({
  method: 'PATCH',
  body: JSON.stringify(body ?? {}),
});

/* ------------------------------------------------------------------ *
 * Normalizers — the backend stores routines with `time_of_day` and
 * status 'pending' | 'done' | 'missed'. These keep the UI shape stable
 * even if a row arrives without optional columns.
 * ------------------------------------------------------------------ */

function normalizeRoutine(row = {}) {
  return {
    id: row.id ?? null,
    title: row.title ?? '',
    time_of_day: row.time_of_day ?? '',
    status: row.status || 'pending',
    completed_at: row.completed_at ?? null,
  };
}

function normalizeAlert(row = {}) {
  return {
    id: row.id ?? null,
    routine_id: row.routine_id ?? null,
    routine_title: row.routine_title ?? row.title ?? '',
    time_of_day: row.time_of_day ?? '',
    message: row.message ?? '',
    created_at: row.created_at ?? null,
    resolved: Boolean(row.resolved),
  };
}

function normalizeCaregiverSummary(raw = {}) {
  const routines = (Array.isArray(raw.routines) ? raw.routines : []).map(normalizeRoutine);
  const alerts = (Array.isArray(raw.alerts) ? raw.alerts : []).map(normalizeAlert);

  const done = routines.filter((routine) => routine.status === 'done').length;
  const total = routines.length;

  return {
    patient: raw.patient ?? {
      id: raw.patient_id ?? null,
      name: raw.patient_name ?? '',
    },
    date: raw.date ?? new Date().toISOString().slice(0, 10),
    current_time: raw.current_time ?? '',
    adherence: {
      completed: done,
      total,
      percent: total ? Math.round((done / total) * 100) : 0,
    },
    routines,
    missedRoutines: routines.filter((routine) => routine.status === 'missed'),
    alerts,
    openAlerts: alerts.filter((alert) => !alert.resolved),
  };
}

/* ------------------------------------------------------------------ */

export function getMemories() {
  return call(() => mockApi.getMemories(), '/api/memories');
}

export function createMemory(data) {
  return call(() => mockApi.createMemory(data), '/api/memories', post(data));
}

export function getRoutines() {
  return call(() => mockApi.getRoutines(), '/api/routines').then((rows) =>
    Array.isArray(rows) ? rows.map(normalizeRoutine) : []
  );
}

export function createRoutine(data) {
  return call(() => mockApi.createRoutine(data), '/api/routines', post(data)).then(
    normalizeRoutine
  );
}

export function completeRoutine(id) {
  return call(
    () => mockApi.completeRoutine(id),
    `/api/routines/${id}/complete`,
    patch()
  ).then(normalizeRoutine);
}

export function askCompanion(question) {
  return call(() => mockApi.askCompanion(question), '/api/ask', post({ question }));
}

export function getCaregiverSummary() {
  return call(
    () => mockApi.getCaregiverSummary(),
    '/api/caregiver/summary'
  ).then(normalizeCaregiverSummary);
}

export function resolveAlert(id) {
  return call(() => mockApi.resolveAlert(id), `/api/alerts/${id}/resolve`, patch());
}

export function advanceDemoTime(minutes = 60) {
  return call(
    () => mockApi.advanceDemoTime(minutes),
    '/api/demo/advance-time',
    post({ minutes })
  );
}

export default {
  API_BASE,
  USE_MOCK,
  getMemories,
  createMemory,
  getRoutines,
  createRoutine,
  completeRoutine,
  askCompanion,
  getCaregiverSummary,
  resolveAlert,
  advanceDemoTime,
};
