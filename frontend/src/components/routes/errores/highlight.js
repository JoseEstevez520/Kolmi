// The colours of the code in this lesson's exercise. Like the reader's own, plus the words of
// exceptions (throw, try, catch…), which the lesson is about.
const RE = [
  ['comment', /\/\/.*/],
  ['string', /"(?:[^"\\]|\\.)*"/],
  ['mark', /@\w+/],
  ['key', /\b(?:public|private|protected|class|interface|implements|extends|static|final|void|new|return|this|if|else|true|false|null|throw|throws|try|catch|super)\b/],
  ['type', /\b(?:int|double|boolean|[A-Z]\w*)\b/],
  ['number', /\b\d+(?:\.\d+)?\b/],
]
const ALL = new RegExp(RE.map(([, re]) => `(${re.source})`).join('|'), 'g')

// One line as a list of { text, kind }.
export function tokens(line) {
  const out = []
  let last = 0
  for (const m of line.matchAll(ALL)) {
    if (m.index > last) out.push({ text: line.slice(last, m.index) })
    out.push({ text: m[0], kind: RE[m.slice(1).findIndex((g) => g !== undefined)][0] })
    last = m.index + m[0].length
  }
  if (last < line.length) out.push({ text: line.slice(last) })
  return out
}
