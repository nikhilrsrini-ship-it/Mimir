// Fallback demo data — Bengaluru senior persona used when USE_MOCK is on or
// the FastAPI backend at :8000 is unreachable during the live demo.
// Field names mirror the backend SQLite schema: routines use `time_of_day`
// and status is 'pending' | 'done' | 'missed'.
// Every mock handler returns a deep copy so callers cannot mutate the seed.

export const patient = {
  id: 1,
  name: 'Raghavendra Rao',
  age: 78,
  city: 'Bengaluru',
  language: 'English / Kannada',
};

const seedMemories = [
  {
    id: 1,
    kind: 'person',
    name: 'Ananya',
    relationship: 'Daughter',
    description:
      'Your daughter. She calls every evening around 5 PM and brings you filter coffee on Sunday mornings.',
    photo_url: null,
    created_at: '2026-11-20T09:00:00',
  },
  {
    id: 2,
    kind: 'person',
    name: 'Dr. Menon',
    relationship: 'Family doctor',
    description:
      'Dr. Menon at Jayanagar Clinic checks your blood pressure once a month and prescribes your BP tablets.',
    photo_url: null,
    created_at: '2026-11-20T09:05:00',
  },
  {
    id: 3,
    kind: 'place',
    name: 'Lalbagh',
    relationship: 'Favourite park',
    description:
      'Lalbagh Botanical Garden, about ten minutes from home. You walk there every morning and rest near the glass house.',
    photo_url: null,
    created_at: '2026-11-20T09:10:00',
  },
  {
    id: 4,
    kind: 'note',
    name: 'Blood pressure tablet',
    relationship: 'Daily medicine',
    description:
      'Your BP tablet (Telma 40) is taken with breakfast, one tablet every morning. It is kept in the kitchen drawer.',
    photo_url: null,
    created_at: '2026-11-20T09:15:00',
  },
];

const seedRoutines = [
  {
    id: 1,
    title: 'Morning walk in Lalbagh',
    time_of_day: '08:00',
    status: 'done',
    completed_at: '2026-12-05T08:12:00',
  },
  {
    id: 2,
    title: 'Breakfast and BP tablet',
    time_of_day: '08:30',
    status: 'done',
    completed_at: '2026-12-05T08:40:00',
  },
  {
    id: 3,
    title: 'Lunch and afternoon rest',
    time_of_day: '13:00',
    status: 'pending',
    completed_at: null,
  },
  {
    id: 4,
    title: 'Evening tea while Ananya calls',
    time_of_day: '17:00',
    status: 'pending',
    completed_at: null,
  },
  {
    id: 5,
    title: 'Dinner and night medicine',
    time_of_day: '20:00',
    status: 'pending',
    completed_at: null,
  },
];

let memories = [];
let routines = [];
let alerts = [];
let nextMemoryId = 1;
let nextRoutineId = 1;
let nextAlertId = 1;
let demoMinutes = 9 * 60; // demo clock starts at 09:00

function minutesOfDay(hhmm) {
  const [hours, minutes] = String(hhmm).split(':').map(Number);
  return (hours || 0) * 60 + (minutes || 0);
}

function formatClock(totalMinutes) {
  const wrapped = ((totalMinutes % 1440) + 1440) % 1440;
  const hours = String(Math.floor(wrapped / 60)).padStart(2, '0');
  const minutes = String(wrapped % 60).padStart(2, '0');
  return `${hours}:${minutes}`;
}

function clone(value) {
  return value == null ? null : JSON.parse(JSON.stringify(value));
}

function reset() {
  memories = clone(seedMemories);
  routines = clone(seedRoutines);
  alerts = [];
  nextMemoryId = memories.length + 1;
  nextRoutineId = routines.length + 1;
  nextAlertId = 1;
  demoMinutes = 9 * 60;
}

// Mark pending routines whose time has passed and raise caregiver alerts.
function markOverdue() {
  const newlyMissed = [];

  for (const routine of routines) {
    if (routine.status !== 'pending') continue;
    if (minutesOfDay(routine.time_of_day) >= demoMinutes) continue;

    routine.status = 'missed';
    newlyMissed.push(clone(routine));

    const alreadyAlerted = alerts.some(
      (alert) => alert.routine_id === routine.id && !alert.resolved
    );
    if (!alreadyAlerted) {
      alerts.push({
        id: nextAlertId++,
        routine_id: routine.id,
        routine_title: routine.title,
        time_of_day: routine.time_of_day,
        message: `${routine.title} was due at ${routine.time_of_day} and was not marked done.`,
        created_at: new Date().toISOString(),
        resolved: false,
      });
    }
  }

  return newlyMissed;
}

function findMemoryAnswer(question) {
  const q = String(question || '').toLowerCase();

  if (q.includes('ananya') || q.includes('daughter') || q.includes('beti')) {
    return {
      answer:
        'Ananya is your daughter. She calls you every evening around 5 PM, and on Sunday mornings she brings filter coffee.',
      sources: memories.filter((m) => m.name === 'Ananya'),
    };
  }

  if (q.includes('menon') || q.includes('doctor') || q.includes('bp') || q.includes('pressure')) {
    return {
      answer:
        'Dr. Menon is your family doctor at Jayanagar Clinic. He checks your blood pressure every month and looks after your BP tablet.',
      sources: memories.filter((m) => m.name === 'Dr. Menon' || m.name === 'Blood pressure tablet'),
    };
  }

  if (q.includes('lalbagh') || q.includes('park') || q.includes('walk')) {
    return {
      answer:
        'Lalbagh is your favourite park, about ten minutes from home. You walk there every morning and sit near the glass house.',
      sources: memories.filter((m) => m.name === 'Lalbagh'),
    };
  }

  if (q.includes('tablet') || q.includes('medicine') || q.includes('medicines')) {
    return {
      answer:
        'Your BP tablet is Telma 40. You take one tablet with breakfast, and it is kept in the kitchen drawer.',
      sources: memories.filter((m) => m.kind === 'note'),
    };
  }

  if (q.includes('routine') || q.includes('today') || q.includes('did i')) {
    const done = routines.filter((r) => r.status === 'done').length;
    const pending = routines
      .filter((r) => r.status === 'pending')
      .map((r) => `${r.title} at ${r.time_of_day}`);
    return {
      answer: pending.length
        ? `You have finished ${done} of ${routines.length} routines today. Still to do: ${pending.join(', ')}.`
        : `You have finished all ${routines.length} routines for today. Well done.`,
      sources: [],
    };
  }

  return {
    answer:
      "I could not find that in your saved memories yet. Ananya can add it for you from the caregiver page, and I will remember it next time.",
    sources: [],
  };
}

export const mockApi = {
  getMemories() {
    return clone(memories);
  },

  createMemory(data = {}) {
    const memory = {
      id: nextMemoryId++,
      kind: data.kind || 'person',
      name: data.name || 'Untitled memory',
      relationship: data.relationship || '',
      description: data.description || '',
      photo_url: data.photo_url || null,
      created_at: new Date().toISOString(),
    };
    memories.unshift(memory);
    return clone(memory);
  },

  getRoutines() {
    markOverdue();
    return clone(routines);
  },

  createRoutine(data = {}) {
    const routine = {
      id: nextRoutineId++,
      title: data.title || 'New routine',
      time_of_day: data.time_of_day || '09:00',
      status: 'pending',
      completed_at: null,
    };
    routines.push(routine);
    routines.sort((a, b) => minutesOfDay(a.time_of_day) - minutesOfDay(b.time_of_day));
    markOverdue();
    return clone(routine);
  },

  completeRoutine(id) {
    const routine = routines.find((r) => r.id === Number(id));
    if (!routine) throw new Error(`Routine ${id} not found`);

    routine.status = 'done';
    routine.completed_at = new Date().toISOString();
    for (const alert of alerts) {
      if (alert.routine_id === routine.id) alert.resolved = true;
    }
    return clone(routine);
  },

  askCompanion(question) {
    const { answer, sources } = findMemoryAnswer(question);
    return {
      question,
      answer,
      sources: clone(sources),
      model: 'mock-local',
    };
  },

  getCaregiverSummary() {
    markOverdue();
    const done = routines.filter((r) => r.status === 'done').length;
    const total = routines.length;

    return {
      patient: clone(patient),
      date: new Date().toISOString().slice(0, 10),
      current_time: formatClock(demoMinutes),
      adherence: {
        completed: done,
        total,
        percent: total ? Math.round((done / total) * 100) : 0,
      },
      routines: clone(routines),
      missedRoutines: clone(routines.filter((r) => r.status === 'missed')),
      alerts: clone(alerts),
      openAlerts: clone(alerts.filter((a) => !a.resolved)),
    };
  },

  resolveAlert(id) {
    const alert = alerts.find((a) => a.id === Number(id));
    if (!alert) throw new Error(`Alert ${id} not found`);
    alert.resolved = true;
    return clone(alert);
  },

  advanceDemoTime(minutes = 60) {
    demoMinutes += Number(minutes) || 0;
    const newlyMissed = markOverdue();
    return {
      minutes_added: Number(minutes) || 0,
      current_time: formatClock(demoMinutes),
      newly_missed: newlyMissed,
      routines: clone(routines),
      alerts: clone(alerts.filter((a) => !a.resolved)),
    };
  },
};

reset();
