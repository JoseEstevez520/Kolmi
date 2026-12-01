// A small copy of what Spring does with the address of a request: which method it goes to, what each
// parameter of that method receives, and what comes back. It covers the two ways data travel in an
// address: a hole of the route (@PathVariable) and a datum after the `?` (@RequestParam).
//
// The routes come from the lesson's data:
//   { name, path: '/item/{id}', params: [{ name, from: 'path' | 'query', type: 'int' | 'String',
//     key?: the name in the address when it is not the parameter's, required?: false,
//     default?: 'all' }], reply: 'Item {id}' }
// Every behaviour here was compared with a real Spring Boot application (see the lesson's notes).

const INT = /^[+-]?\d+$/
const decode = (s) => {
  try {
    return decodeURIComponent(s)
  } catch {
    return s
  }
}
const inInt = (n) => n >= -2147483648 && n <= 2147483647

// What a person types after the host: always starts with `/`; what follows `#` never reaches the server.
export function normalize(input) {
  const s = (input ?? '').trim().split('#')[0]
  return s.startsWith('/') ? s : `/${s}`
}

function parseQuery(qs) {
  const found = new Map()
  const order = []
  for (const part of qs.split('&')) {
    if (!part) continue
    const at = part.indexOf('=')
    const name = decode((at < 0 ? part : part.slice(0, at)).replace(/\+/g, ' '))
    const value = at < 0 ? '' : decode(part.slice(at + 1).replace(/\+/g, ' '))
    if (!found.has(name)) found.set(name, [])
    found.get(name).push(value)
    order.push({ name, value, raw: part })
  }
  return { found, order }
}

// The segments of a path matched against a route: the holes' values by name, or null if it does not match.
function match(pattern, segments) {
  const want = pattern.split('/')
  if (want.length !== segments.length) return null
  const holes = {}
  for (let i = 0; i < want.length; i++) {
    const hole = /^\{(.+)\}$/.exec(want[i])
    if (hole) {
      if (segments[i] === '') return null
      holes[hole[1]] = decode(segments[i])
    } else if (want[i] !== segments[i]) return null
  }
  return holes
}

const fill = (text, args) => text.replace(/\{(\w+)\}/g, (_, k) => String(args.find((a) => a.name === k)?.value ?? 'null'))

// Returns { status, route, args: [{ name, value, source }], why, body, query, holes }.
// `why` says what went wrong: { kind: 'no-route' | 'missing' | 'not-number' | 'no-hole', param?, text? }.
export function handle(routes, input) {
  const url = normalize(input)
  const at = url.indexOf('?')
  const path = at < 0 ? url : url.slice(0, at)
  const { found, order } = parseQuery(at < 0 ? '' : url.slice(at + 1))
  const segments = path.split('/')
  for (const route of routes) {
    const holes = match(route.path, segments)
    if (!holes) continue
    const args = []
    for (const p of route.params) {
      const key = p.key || p.name
      let raw
      let source = p.from
      if (p.from === 'path') {
        if (!(key in holes)) return { status: 500, route: route.name, args, why: { kind: 'no-hole', param: p.name, key }, query: order, holes }
        raw = holes[key]
      } else {
        const sent = found.get(key)
        raw = sent ? (p.type === 'int' ? sent[0] : sent.join(',')) : undefined // a repeated datum: the first for a number, all joined for a text
        if (p.default !== undefined && (raw === undefined || raw === '')) {
          raw = p.default
          source = 'default'
        } else if (raw === undefined) {
          if (p.required === false) {
            args.push({ name: p.name, value: null, source: 'none', type: p.type })
            continue
          }
          return { status: 400, route: route.name, args, why: { kind: 'missing', param: p.name, key }, query: order, holes }
        }
      }
      let value = raw
      if (p.type === 'int') {
        const clean = raw.trim() // Spring ignores spaces around a number
        if (!INT.test(clean) || !inInt(parseInt(clean, 10))) return { status: 400, route: route.name, args, why: { kind: 'not-number', param: p.name, text: raw, from: p.from }, query: order, holes }
        value = parseInt(clean, 10)
      }
      args.push({ name: p.name, value, source, type: p.type })
    }
    return { status: 200, route: route.name, args, body: fill(route.reply, args), query: order, holes }
  }
  return { status: 404, route: null, args: [], why: { kind: 'no-route' }, query: order, holes: {} }
}

// The address cut in the pieces the lab paints: the text of the path, what filled each hole, and each
// datum after the `?` (used by the method or not).
export function pieces(routes, input, result) {
  const url = normalize(input)
  const at = url.indexOf('?')
  const path = at < 0 ? url : url.slice(0, at)
  const out = []
  const route = routes.find((r) => r.name === result.route)
  const want = route ? route.path.split('/') : null
  const segs = path.split('/')
  segs.forEach((s, i) => {
    if (i > 0) out.push({ t: '/' })
    if (!s) return
    const hole = want && want.length === segs.length && /^\{.+\}$/.test(want[i] || '')
    out.push({ t: s, c: hole ? 'amber' : '' })
  })
  if (at >= 0) {
    out.push({ t: '?', c: 'muted' })
    const used = new Set((route?.params || []).filter((p) => p.from === 'query').map((p) => p.key || p.name))
    url
      .slice(at + 1)
      .split('&')
      .forEach((part, i, all) => {
        const name = decode((part.split('=')[0] || '').replace(/\+/g, ' '))
        out.push({ t: part, c: part && used.has(name) ? 'cyan' : 'muted', ignored: !!part && !used.has(name) && !!route })
        if (i < all.length - 1) out.push({ t: '&', c: 'muted' })
      })
  }
  return out
}
