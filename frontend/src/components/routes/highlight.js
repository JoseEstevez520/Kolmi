// A very small colouring for the few kinds of code a lesson shows. It is not a parser: it only
// has to read well on short, hand-written examples.
const RULES = {
  java: [
    ['comment', /\/\/.*/],
    ['string', /"(?:[^"\\]|\\.)*"/],
    ['mark', /@\w+/],
    ['key', /\b(?:public|private|protected|class|interface|implements|extends|static|final|void|new|return|this|package|import|if|else|throw|throws|try|catch|super|true|false|null)\b/],
    ['type', /\b(?:int|double|boolean|[A-Z]\w*)\b/],
    ['number', /\b\d+(?:\.\d+)?\b/],
  ],
  xml: [
    ['comment', /<!--.*?-->/],
    ['key', /<\/?[\w.:-]+>?|\/?>/],
  ],
  props: [
    ['comment', /^#.*/],
    ['key', /^[\w.-]+(?==)/],
    ['string', /(?<==).+/],
  ],
  http: [
    ['key', /^(?:GET|POST)\b/],
    ['number', /\b(?:200|404|500)\b.*/],
    ['type', /^[\w-]+(?=:)/],
    ['mark', /<\/?\w+>/],
  ],
  html: [['key', /<\/?\w+>/]],
  // A Thymeleaf template: the tags, the th: marks, and what each mark is given.
  thymeleaf: [
    ['comment', /<!--.*?-->/],
    ['key', /<\/?[\w-]+/],
    ['mark', /\bth:[\w-]+/],
    ['string', /"[^"]*"/],
    ['key', /\/?>/],
  ],
  text: [],
}

// One line as a list of { text, kind }.
export function tokens(line, lang = 'java') {
  const rules = RULES[lang] || []
  if (!rules.length) return [{ text: line }]
  const all = new RegExp(rules.map(([, re]) => `(${re.source})`).join('|'), 'g')
  const out = []
  let last = 0
  for (const m of line.matchAll(all)) {
    if (m.index > last) out.push({ text: line.slice(last, m.index) })
    out.push({ text: m[0], kind: rules[m.slice(1).findIndex((g) => g !== undefined)][0] })
    last = m.index + m[0].length
  }
  if (last < line.length) out.push({ text: line.slice(last) })
  return out
}

// "1,3-5" as the set {1, 3, 4, 5}.
export function lineSet(spec) {
  const set = new Set()
  for (const part of String(spec || '').split(',').filter(Boolean)) {
    const [from, to = from] = part.split('-').map(Number)
    for (let n = from; n <= to; n++) set.add(n)
  }
  return set
}
