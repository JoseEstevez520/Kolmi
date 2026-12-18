import { DOMAINS } from '../domains/index.js'
import { PIECES } from '../engine/layout.js'
import { ENGINE_PIECES } from '../pieces/index.js'

// A subject says which brief and which extra parts a video gets:
//   general              the engine alone
//   <domain>             a domain's brief, no extra parts
//   <domain>/<set>       a domain's brief plus one of its content sets
//   <set>                a bare set name, when exactly one domain has it (an alias)
export function resolveSubject(subject = 'general') {
  if (subject === 'general') return { name: 'general', domain: null, set: null }
  if (subject.includes('/')) {
    const [d, s] = subject.split('/')
    const domain = DOMAINS[d]
    const set = domain?.sets?.[s]
    if (!set) throw new Error(`Unknown subject "${subject}"`)
    return { name: subject, domain, set }
  }
  if (DOMAINS[subject]) return { name: subject, domain: DOMAINS[subject], set: null }
  const owners = Object.values(DOMAINS).filter((d) => d.sets?.[subject])
  if (owners.length === 1) return { name: `${owners[0].name}/${subject}`, domain: owners[0], set: owners[0].sets[subject] }
  throw new Error(owners.length ? `Subject "${subject}" is in several domains; write domain/${subject}` : `Unknown subject "${subject}"`)
}

/** Canonical subject names (what a caller may list), computed from the registry. */
export function subjects() {
  return ['general', ...Object.values(DOMAINS).flatMap((d) => [d.name, ...Object.keys(d.sets ?? {}).map((s) => `${d.name}/${s}`)])]
}

/** The engine-level pieces a domain loads: the ones its `pieces` list names (the engine alone loads none, and a subject's prompt carries only what its videos use). */
export function enginePieces(domain, set) {
  // A set may narrow the list to what its videos use, so its prompt stays small.
  return Object.fromEntries((set?.pieces ?? domain?.pieces ?? []).filter((n) => ENGINE_PIECES[n]).map((n) => [n, ENGINE_PIECES[n]]))
}

/** Every part beyond the base pieces, by name: the engine-level ones and each registered set's. */
export function allSetParts() {
  const parts = { ...ENGINE_PIECES }
  for (const d of Object.values(DOMAINS)) for (const set of Object.values(d.sets ?? {})) Object.assign(parts, set.parts)
  return parts
}

/** The layout of every piece: the engine's base pieces and those of every registered set. */
export function pieceTable() {
  const table = { ...PIECES }
  for (const [name, part] of Object.entries(allSetParts())) table[name] = part.layout
  return table
}
