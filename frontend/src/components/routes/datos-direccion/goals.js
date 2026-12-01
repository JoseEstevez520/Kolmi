// A goal of the address lab is a set of conditions on what the application answers, all of which must
// hold. They are data, so the goals live with the lesson:
//   { status: 404 }                       the answer has that code
//   { route: 'one' }                      it was that method that was called (or tried)
//   { args: { id: 12 } }                  those parameters got those values
//   { defaulted: ['kind'] }               those parameters got their default (nothing in the address)
//   { why: 'missing' }                    the problem was that (see engine.js)
export function meets(when, result) {
  if (when.status !== undefined && result.status !== when.status) return false
  if (when.route !== undefined && result.route !== when.route) return false
  if (when.why !== undefined && result.why?.kind !== when.why) return false
  if (when.args) {
    for (const [name, value] of Object.entries(when.args)) {
      const got = result.args.find((a) => a.name === name)
      if (!got || got.value !== value) return false
    }
  }
  if (when.defaulted) {
    for (const name of when.defaulted) if (result.args.find((a) => a.name === name)?.source !== 'default') return false
  }
  return true
}
