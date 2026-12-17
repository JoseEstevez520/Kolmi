import vm from 'node:vm'
import { readFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { stripCodeFence } from './text.mjs'

// The gate for arm (e): a spec in the js-study-videos format must load, be shaped as that series expects
// (what its build script reads), and keep every box in the frame. That series checks overflow with a
// browser and the code's claims with `checks`; here we apply the checks a program can: shape,
// bounds and unique keys per beat. (A weaker gate than the OpenUI one, which also checks text capacity.)
const HERE = dirname(fileURLToPath(import.meta.url))
const LIB = readFileSync(resolve(HERE, '..', 'prompts', 'js-study-videos', 'lib.mjs'), 'utf8').replace(/export const /g, 'const ')
const FRAME = { w: 1920, h: 1000 }

export function extractSpec(output) {
  const t = stripCodeFence(output)
  return t.replace(/^\s*import\s+[^;]*from\s+["'][^"']*lib\.mjs["'];?\s*$/m, '').replace(/export\s+default\s+/, '__spec = ')
}

export function validateSpec(output) {
  const errors = []
  const add = (where, message) => errors.push({ where, message })
  let spec
  try {
    const ctx = vm.createContext({})
    spec = vm.runInContext(`(() => {\n${LIB}\nlet __spec;\n${extractSpec(output)}\n;return __spec })()`, ctx, { timeout: 2000 })
  } catch (e) {
    return { ok: false, errors: [{ where: 'script', message: `The script does not run: ${e.message}` }] }
  }
  if (!spec || typeof spec !== 'object' || !Array.isArray(spec.beats)) {
    return { ok: false, errors: [{ where: 'script', message: 'It must export default { title, beats: [...] }' }] }
  }
  if (typeof spec.title !== 'string') add('script', 'title must be a string')
  if (spec.beats.length < 3 || spec.beats.length > 40) add('script', `${spec.beats.length} beats; between 3 and 40`)
  let code = null
  spec.beats.forEach((b, i) => {
    const where = `Beat ${i + 1}`
    if (typeof b.say !== 'string' || !b.say.trim()) add(where, 'say must be a sentence of narration')
    if (b.code) {
      if (!Array.isArray(b.code) || b.code.some((l) => typeof l !== 'string')) add(where, 'code must be an array of strings')
      else { code = b.code; if (code.length > 10) add(where, `code has ${code.length} lines; at most 10`) }
    }
    for (const n of b.hl ?? []) if (!Number.isInteger(n) || !code || n < 0 || n >= code.length) add(where, `hl ${n} is not a line of the code on screen`)
    const keys = new Set()
    for (const p of b.v ?? []) {
      if (!p || typeof p.k !== 'string') { add(where, 'every primitive needs a key `k`'); continue }
      if (keys.has(p.k)) add(where, `key "${p.k}" is used twice in the same beat`)
      keys.add(p.k)
      if (p.l) continue
      const ok = [p.x, p.y, p.w, p.h].every(Number.isFinite)
      if (!ok) { add(where, `"${p.k}" has no numeric x, y, w, h`); continue }
      if (p.x < 0 || p.y < 0 || p.x + p.w > FRAME.w || p.y + p.h > FRAME.h) add(where, `"${p.k}" leaves the frame (x ${p.x}, y ${p.y}, w ${p.w}, h ${p.h}; the frame is ${FRAME.w}x${FRAME.h})`)
    }
  })
  return { ok: errors.length === 0, errors, beats: spec.beats.length }
}
