import { api } from './api.js'
import { confirmed, profile } from './auth.js'
import { closeTour } from './tour.js'

// A new student's first steps (WelcomeView) are offered once, kept on their profile on the server.
// `null` is "not yet"; a snapshot from before the field existed has none, which is not "not yet".
export async function needsFirstRun() {
  await confirmed
  const me = profile.value
  return me?.role === 'student' && me.first_run_done_at === null
}

// Done or skipped: it does not come back, and neither does the guided tour a new account gets.
export async function finishFirstRun() {
  closeTour()
  const answer = await api.finishFirstRun()
  if (profile.value) profile.value = { ...profile.value, first_run_done_at: answer.first_run_done_at }
}
