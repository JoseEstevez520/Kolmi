// Helpers a part's `check` uses, shared by the core parts (validate.js) and every set's parts
// so they write the same messages. A part's check runs as `check(props, where, add)` where
// `add(where, message)` records one problem; `checks` prefixes the part's name and keeps the
// message wording identical across core and set parts.

export const arrayOf = (v) => (Array.isArray(v) ? v : [])

export function checks(name, where, add) {
  const long = (value, max, what) => {
    if (typeof value === 'string' && value.length > max) {
      add(where, `${name}: ${what} is ${value.length} characters; keep it to ${max}`)
    }
  }
  const count = (list, max, what) => {
    if (arrayOf(list).length > max) add(where, `${name}: ${arrayOf(list).length} ${what}; at most ${max}`)
  }
  return { long, count, arrayOf }
}
