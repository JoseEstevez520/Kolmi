// Small text helpers for turning a model's reply into the thing an arm produces. No tokenizing.

// Strip a ```fence``` (json or otherwise) if the whole reply is wrapped in one.
export function stripCodeFence(text) {
  const t = String(text ?? '').trim()
  const m = t.match(/^```(?:[a-zA-Z0-9_-]+)?\s*\n([\s\S]*?)\n?```$/m)
  return m ? m[1].trim() : t
}

// Pull the first balanced JSON object out of a reply (tolerates prose and fences around it).
export function extractJson(text) {
  const t = stripCodeFence(text)
  const start = t.indexOf('{')
  if (start < 0) throw new Error('No JSON object found in the reply')
  let depth = 0
  let inString = false
  let escape = false
  for (let i = start; i < t.length; i++) {
    const c = t[i]
    if (inString) {
      if (escape) escape = false
      else if (c === '\\') escape = true
      else if (c === '"') inString = false
      continue
    }
    if (c === '"') inString = true
    else if (c === '{') depth++
    else if (c === '}') {
      depth--
      if (depth === 0) {
        const slice = t.slice(start, i + 1)
        return JSON.parse(slice)
      }
    }
  }
  throw new Error('Unbalanced JSON in the reply')
}

// Split a reply written as several ```lang path=...``` blocks into { path: content } entries,
// for arms (c)/(d) that hand the harness several files. Falls back to the whole reply when there
// are no blocks.
export function extractFiles(text) {
  const t = String(text ?? '')
  const re = /```(?:html|tsx|jsx|css|js)?\s*(?:path\s*=\s*)?([A-Za-z0-9_./-]+)?\s*\n([\s\S]*?)\n?```/g
  const files = {}
  let m
  while ((m = re.exec(t)) !== null) {
    const path = (m[1] || '').trim()
    const content = m[2].trimEnd()
    if (path) files[path] = content
    else if (!files.default) files.default = content
  }
  return files
}
