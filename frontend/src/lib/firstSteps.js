import { computed, ref } from 'vue'
import { api } from './api.js'
import { profile } from './auth.js'

// An admin's first steps on a new instance. What is done is read from the instance itself, never
// kept as a flag: a language was chosen, there are sections, a timetable has slots, someone has
// joined. What is kept in this browser (as the tour is) is only what the admin chose: a step
// skipped, or the whole list dismissed.
const SKIPPED = 'kolmi.firstSteps.skipped'
const DISMISSED = 'kolmi.firstSteps.dismissed'

function read(key, fallback) {
  try {
    return JSON.parse(localStorage.getItem(key)) ?? fallback
  } catch {
    return fallback
  }
}

function write(key, value) {
  try {
    localStorage.setItem(key, JSON.stringify(value))
  } catch {
    // Blocked storage: the list may come back next time, which is harmless.
  }
}

export const STEPS = ['language', 'structure', 'schedule', 'invite']

// null until the instance has answered.
export const state = ref(null)
const skipped = ref(read(SKIPPED, []))
const dismissed = ref(read(DISMISSED, false))

const doneOf = {
  language: (s) => s.language,
  structure: (s) => s.sections > 0,
  schedule: (s) => s.slots > 0,
  // The admin is one of the members: an invite worked once someone else is in.
  invite: (s) => s.members > 1,
}

export const steps = computed(() =>
  STEPS.map((id) => ({
    id,
    done: Boolean(state.value && doneOf[id](state.value)),
    skipped: skipped.value.includes(id),
  })),
)

// Shown to an admin while some step is neither done nor skipped, until dismissed.
export const firstStepsVisible = computed(
  () =>
    profile.value?.role === 'admin' &&
    state.value !== null &&
    !dismissed.value &&
    steps.value.some((step) => !step.done && !step.skipped),
)

export async function loadFirstSteps() {
  if (profile.value?.role !== 'admin') return
  try {
    state.value = await api.firstSteps()
  } catch {
    // Not shown when it can't be read: the rest of Home works the same.
  }
}

export function skipStep(id) {
  skipped.value = [...new Set([...skipped.value, id])]
  write(SKIPPED, skipped.value)
}

export function dismissFirstSteps() {
  dismissed.value = true
  write(DISMISSED, true)
}
