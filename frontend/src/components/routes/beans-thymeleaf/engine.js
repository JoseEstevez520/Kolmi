// A very small stand-in for Thymeleaf, enough for the marks the lesson teaches: th:text, th:if,
// th:unless, th:each, th:href and th:replace. A template is a tree of nodes, and the source code
// the learner reads is *written from that tree*, so what is shown and what is rendered cannot
// disagree. Its results were checked against a real Spring Boot application (see the tests).
//
// node = { tag, text?, if?, unless?, each?: [name, list], href?, replace?, body?, children?, sample? }
//   text      th:text="${text}"         replaces what is inside the tag with the datum
//   if        th:if="${if}"             the tag stays only when the datum is true
//   unless    th:unless="${unless}"     the tag stays only when the datum is not true
//   each      th:each="name : ${list}"  the tag is repeated for each element
//   href      th:href="@{href}"         a link to a route of the application
//   replace   th:replace="~{file :: name}"  the tag is replaced by a fragment
//   body      the text written inside the tag (an example when there is a th:text)

export const escapeHtml = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')

// ---- the source the learner reads -------------------------------------------------------------

function openTag(n) {
  const marks = []
  if (n.each) marks.push(`th:each="${n.each[0]} : \${${n.each[1]}}"`)
  if (n.if) marks.push(`th:if="\${${n.if}}"`)
  if (n.unless) marks.push(`th:unless="\${${n.unless}}"`)
  if (n.text) marks.push(`th:text="\${${n.text}}"`)
  if (n.href !== undefined) marks.push(`th:href="@{${n.href}}"`)
  if (n.replace) marks.push(`th:replace="~{${n.replace}}"`)
  if (n.fragment) marks.push(`th:fragment="${n.fragment}"`)
  return `<${[n.tag, ...marks].join(' ')}>`
}

// The template as lines of text, indented.
export function sourceLines(nodes, depth = 0) {
  const pad = '    '.repeat(depth)
  return nodes.flatMap((n) => {
    const inner = n.text ? n.sample ?? '' : n.body ?? ''
    if (n.children?.length) return [`${pad}${openTag(n)}`, ...sourceLines(n.children, depth + 1), `${pad}</${n.tag}>`]
    return [`${pad}${openTag(n)}${inner}</${n.tag}>`]
  })
}
export const source = (nodes) => sourceLines(nodes).join('\n')

// ---- what comes out ---------------------------------------------------------------------------

// A datum is "true" for th:if when it is not missing and not false.
export const truthy = (v) => v !== undefined && v !== null && v !== false

export const show = (v) => (v === undefined || v === null ? '' : String(v))

// The page: a list of { tag, text?, href?, children? }. `fragments` holds the nodes a
// th:replace can take, by "file :: name".
export function render(nodes, model = {}, fragments = {}) {
  const out = []
  for (const n of nodes) {
    if (n.each) {
      const list = model[n.each[1]]
      for (const item of Array.isArray(list) ? list : []) out.push(...one(n, { ...model, [n.each[0]]: item }, fragments))
    } else out.push(...one(n, model, fragments))
  }
  return out
}

function one(n, scope, fragments) {
  if (n.if && !truthy(scope[n.if])) return []
  if (n.unless && truthy(scope[n.unless])) return []
  if (n.replace) return render(fragments[n.replace] ?? [], scope, fragments)
  const el = { tag: n.tag }
  if (n.text) el.text = show(scope[n.text])
  else if (n.body !== undefined && !n.children?.length) el.text = n.body
  if (n.href !== undefined) el.href = n.href
  if (n.children?.length) el.children = render(n.children, scope, fragments)
  return [el]
}

// The HTML that reaches the browser: the same elements, with no th: marks left.
export function htmlLines(els, depth = 0) {
  const pad = '    '.repeat(depth)
  return els.flatMap((e) => {
    const open = e.href !== undefined ? `<${e.tag} href="${e.href}">` : `<${e.tag}>`
    if (e.children?.length) return [`${pad}${open}`, ...htmlLines(e.children, depth + 1), `${pad}</${e.tag}>`]
    return [`${pad}${open}${escapeHtml(e.text ?? '')}</${e.tag}>`]
  })
}
export const html = (els) => htmlLines(els).join('\n')

// Same page as a flat list of strings, to compare two renders and for tests: "h1:Teclado".
export const flat = (els) => els.flatMap((e) => (e.children?.length ? [`${e.tag}>`, ...flat(e.children)] : [`${e.tag}:${e.text ?? ''}${e.href !== undefined ? `@${e.href}` : ''}`]))
export const same = (a, b) => JSON.stringify(flat(a)) === JSON.stringify(flat(b))

// ---- the controller side ----------------------------------------------------------------------

const literal = (v) => (Array.isArray(v) ? `List.of(${v.map(literal).join(', ')})` : typeof v === 'string' ? `"${v}"` : String(v))

// The controller's lines that fill the Model, one `addAttribute` per datum.
export const modelLines = (model) => Object.entries(model).map(([k, v]) => `model.addAttribute("${k}", ${literal(v)});`)

// How a datum looks in the Model's table.
export const cell = (v) => (Array.isArray(v) ? `[${v.map(cell).join(', ')}]` : typeof v === 'string' ? `"${v}"` : String(v))
