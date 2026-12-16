// The expected answer of each exercise, built from the same data the exercise checks against.
// A solution is a list of entries: { lines?: [text], code?: string, lang?: string, title?: string }.

const entry = (lines) => ({ lines: (lines || []).filter((line) => line != null && line !== '') })

// First accepted text of a gap: a string, the first string in a list, or the source of a pattern.
function gapText(gap) {
  const accept = gap?.accept
  const one = Array.isArray(accept) ? accept.find((a) => typeof a === 'string') ?? accept[0] : accept
  if (one == null) return '___'
  return typeof one === 'string' ? one : (one.source ?? String(one))
}

export function fillGaps(code, gaps = {}) {
  return String(code).replace(/\[\[(\w+)\]\]/g, (whole, id) => {
    const text = gapText(gaps[id])
    return text ?? whole
  })
}

export function quizSolution(data) {
  return entry((data.options || []).filter((o) => o.ok).map((o) => o.text))
}

export function sortSolution(data) {
  const labels = new Map((data.choices || []).map((c) => [c.id, c.label]))
  return entry((data.items || []).map((item) => `${item.text} — ${labels.get(item.answer) ?? item.answer}`))
}

export function relateSolution(data) {
  return entry((data.pairs || []).map((pair) => `${pair.term} — ${pair.desc}`))
}

export function orderSolution(data) {
  return entry((data.steps || []).map((step, i) => `${i + 1}. ${step.text}`))
}

export function gapsSolution(data) {
  return [{ code: fillGaps(data.code, data.gaps), lang: data.lang || 'java', title: data.title }]
}

export function blocksSolution(round) {
  return entry([(round.answer || []).join(' ')])
}

// The program built by the pieces that belong in the answer.
export function designSolution(round) {
  const body = (round.pieces || []).filter((p) => p.ok).map((p) => p.code)
  const sep = round.join ?? '\n\n'
  let code = body.join(sep)
  if (round.wrap) {
    const [open, close] = round.wrap
    code = [open, body.map((b) => b.split('\n').map((l) => (l ? `    ${l}` : l)).join('\n')).join(sep), close].join('\n')
  }
  return [{ code, lang: 'java' }]
}

export function assignSolution(round) {
  return entry((round?.params || []).map((p) => `${p.label} — \`${p.answer}\``))
}

export function pagePickSolution(pages) {
  const at = (pages || []).findIndex((p) => p.ok)
  if (at < 0) return []
  return entry([`${'ABC'[at]}${pages[at].why ? ` — ${pages[at].why}` : ''}`])
}

export function treeSolution(data) {
  const names = new Map((data.tree || []).filter((n) => n.kind === 'folder').map((n) => [n.id, n.name]))
  return entry((data.files || []).map((f) => `${f.name} — ${names.get(f.answer) ?? f.answer}`))
}

export function planSolution(data) {
  const names = new Map((data.columns || []).map((c) => [c.id, c.title]))
  return entry((data.items || []).map((item) => `${item.text} — ${names.get(item.where) ?? item.where}`))
}

export function routeMapSolution(data) {
  return entry((data.candidates || []).map((c) => `${c.url} — ${c.works ? 'Responde' : '404'}`))
}

export function traceSolution(step) {
  return entry([step?.response])
}

export function exceptionTraceSolution(round, labels = {}) {
  const where = ([file, line]) => `${round.files[file]?.name ?? file}:${line + 1}`
  return entry([
    `${labels.throw || 'throw'}: ${round.throwAt ? where(round.throwAt) : labels.none || 'none'}`,
    `${labels.catch || 'catch'}: ${round.catchAt ? where(round.catchAt) : labels.nobody || 'nobody'}`,
    `${labels.status || 'status'}: ${round.status}`,
  ])
}

export function urlPartsSolution(round) {
  const part = round?.[round?.answer]
  return entry([part == null ? round?.answer : String(part)])
}

export function tryAppSolution(round, choices = []) {
  const choice = choices.find((c) => c.id === round?.answer)
  return entry([choice?.label ?? round?.answer])
}

export function compileLabSolution(round) {
  if (!round) return []
  const lines = (round.lines || []).map((l) => (l.bad ? l.bad : l.text))
  if (round.add?.line) lines.splice(Math.max(0, lines.length - 2), 0, round.add.line)
  return [{ code: lines.join('\n'), lang: 'java', title: `${round.name}.java` }]
}

// The order Spring can create the beans in, and what each constructor receives.
export function containerSolution(round) {
  const beans = (round?.classes || []).filter((c) => (c.marks || []).length)
  const bean = (name) => name[0].toLowerCase() + name.slice(1)
  const created = new Set()
  const left = [...beans]
  const lines = []
  while (left.length) {
    const at = left.findIndex((c) => (c.needs || []).every((n) => created.has(n.gets)))
    if (at < 0) break
    const c = left.splice(at, 1)[0]
    created.add(bean(c.name))
    const needs = (c.needs || []).map((n) => `${n.label}: \`${n.gets}\``).join(', ')
    lines.push(`${c.name}${needs ? ` — ${needs}` : ''}`)
  }
  return entry(lines)
}
