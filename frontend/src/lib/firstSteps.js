import { computed, ref } from 'vue'
import { api } from './api.js'
import { profile } from './auth.js'

// An admin's first steps on a new instance. What is done is read from the instance itself, never
// kept as a flag: a language was chosen, there are sections, someone has joined. The timetable is
// left to fill in later, from its own page. What is kept in this browser (as the tour is) is only
// what the admin chose or saw: a step skipped, the whole card dismissed, and that it was seen at
// work (so that an admin who never saw it is not shown a finished one).
const SKIPPED = 'kolmi.firstSteps.skipped'
const DISMISSED = 'kolmi.firstSteps.dismissed'
const SEEN = 'kolmi.firstSteps.seen'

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

export const STEPS = ['language', 'structure', 'invite']

// null until the instance has answered.
export const state = ref(null)
const skipped = ref(read(SKIPPED, []))
const dismissed = ref(read(DISMISSED, false))
const seen = ref(read(SEEN, false))

const doneOf = {
  language: (s) => s.language,
  structure: (s) => s.sections > 0,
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

// The counted steps are the ones not skipped (a done one counts even if it was skipped first).
const counted = computed(() => steps.value.filter((s) => s.done || !s.skipped))
export const total = computed(() => counted.value.length)
export const doneCount = computed(() => counted.value.filter((s) => s.done).length)
// Nothing left to do: every counted step is done (or all were skipped).
export const allSettled = computed(() => state.value !== null && doneCount.value === total.value)

// Shown to an admin until dismissed: while something is left, and afterwards (as the suggestions
// alone) only where it was seen at work.
export const firstStepsVisible = computed(
  () => profile.value?.role === 'admin' && state.value !== null && !dismissed.value && (!allSettled.value || seen.value),
)

export async function loadFirstSteps() {
  if (profile.value?.role !== 'admin') return
  try {
    state.value = await api.firstSteps()
    if (!allSettled.value && !seen.value) {
      seen.value = true
      write(SEEN, true)
    }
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
