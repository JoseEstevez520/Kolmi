// Moving steps between the pool and the slots, kept apart from the component so it can be tested.
// `slots[k]` is the step in slot k (or null); `locked` is the set of slots that cannot change.

// Put `step` into slot `to`. The step may come from the pool or from another slot; whatever was in
// `to` goes to the slot the step left (a swap), or back to the pool when the step came from there.
// A locked slot, on either end, leaves everything as it was (the same array comes back).
export function placeStep(slots, locked, step, to) {
  const from = slots.indexOf(step)
  if (locked.has(to) || (from >= 0 && locked.has(from)) || from === to) return slots
  const next = [...slots]
  const displaced = next[to]
  next[to] = step
  if (from >= 0) next[from] = displaced
  return next
}

// Send the step in slot `k` back to the pool.
export function takeStep(slots, locked, k) {
  if (locked.has(k) || slots[k] === null) return slots
  return slots.map((s, n) => (n === k ? null : s))
}

// The slot a step lands in when it is moved `by` places up (-1) or down (1), or -1 if it cannot.
export function nudgeTarget(slots, locked, k, by) {
  const to = k + by
  if (slots[k] === null || locked.has(k) || to < 0 || to >= slots.length || locked.has(to)) return -1
  return to
}
