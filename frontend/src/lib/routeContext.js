import { ref } from 'vue'

// Where the person is inside a Route, for the assistant: the reader sets it as the block and the
// exercise change, and every chat question carries it (the server checks it before using it).
const context = ref(null)
// Exercises where the assistant was asked while they were open and unsolved: their next result
// is not a first try.
const assisted = new Set()

export function setRouteContext(next) {
  context.value = next ? { ...next } : null
}

export function clearRouteContext() {
  context.value = null
  assisted.clear()
}

export function getRouteContext() {
  return context.value
}

export function markExerciseSolved(id) {
  if (context.value?.exercise?.id === id) context.value = { ...context.value, exercise: { id, status: 'solved' } }
}

export function usedAssistant(id) {
  return assisted.has(id)
}

// Revealing an exercise's solution counts as help, like asking the assistant while it is open.
export function markExerciseAssisted(id) {
  if (id != null && id !== '') assisted.add(id)
}

// What the chat adds to a question: the context, and a mark on the open exercise.
export function routeChatExtra() {
  const ctx = context.value
  if (!ctx) return {}
  if (ctx.exercise && ctx.exercise.status !== 'solved') assisted.add(ctx.exercise.id)
  return { route_context: ctx }
}
