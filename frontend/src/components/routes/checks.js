// What «right» means for the exercises that put things in order, kept apart so it can be tested.

// Steps placed in slots (`slots[k]` is the step in slot k, or null): the slots whose step is not
// the one that belongs there. An empty slot counts as wrong.
export const wrongSlots = (slots) => slots.map((step, k) => (step === k ? -1 : k)).filter((k) => k >= 0)

// Whether what was built is any of the accepted answers.
export const isAccepted = (made, accepted) =>
  accepted.some((answer) => answer.length === made.length && answer.every((piece, i) => piece === made[i]))

// Where a built line first leaves the answer: the index of the first piece that differs, or the
// length of what was built when it is only too short.
export function firstMismatch(made, answer) {
  const i = made.findIndex((piece, k) => piece !== answer[k])
  return i < 0 ? made.length : i
}
