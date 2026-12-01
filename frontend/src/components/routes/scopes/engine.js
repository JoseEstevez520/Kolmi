// What Spring does with a bean that keeps a name in an attribute, under each scope. The lesson's lab
// sends requests from two people and this works out which object each one uses and what it answers.
// The scopes: 'singleton' (one object), 'prototype' (a new one each time the bean is asked for; the
// controller asks once, when it is created), 'request' (one per request) and 'session' (one per person).
// What it says to the person (the replies) comes from the lesson, as templates with {nombre}.

export const SCOPES = ['singleton', 'prototype', 'request', 'session']

export function start(scope) {
  const shared = scope === 'singleton' || scope === 'prototype'
  return {
    scope,
    objects: shared ? [{ id: 1, owner: null, nombre: null, gone: false }] : [],
    created: shared ? 1 : 0,
    log: [],
  }
}

const fill = (template, nombre) => template.replace('{nombre}', nombre === null ? 'null' : nombre)

// One request: `who` is { id, name }; `route` is 'entrar' (keeps the name) or 'perfil' (uses it).
export function run(state, who, route, replies) {
  let objects = state.objects.map((o) => ({ ...o }))
  let created = state.created
  let obj
  if (state.scope === 'request') {
    objects.forEach((o) => (o.gone = true))
    obj = { id: created + 1, owner: who.id, nombre: null, gone: false }
    objects.push(obj)
    created += 1
  } else if (state.scope === 'session') {
    obj = objects.find((o) => o.owner === who.id)
    if (!obj) {
      obj = { id: created + 1, owner: who.id, nombre: null, gone: false }
      objects.push(obj)
      created += 1
    }
  } else {
    obj = objects[0]
  }
  if (route === 'entrar') obj.nombre = who.name
  const reply = fill(replies[route], obj.nombre)
  return { ...state, objects, created, log: [...state.log, { who: who.id, route, obj: obj.id, reply }] }
}

// What has happened so far, as the things the lab asks for.
export function facts(state, people, replies) {
  const { log } = state
  const nameOf = (id) => people.find((p) => p.id === id).name
  const other = (id) => people.find((p) => p.id !== id)
  let shared = false
  let mixed = false
  let forgot = false
  let kept = false
  log.forEach((e, i) => {
    if (log.some((f, j) => j < i && f.who !== e.who && f.obj === e.obj)) shared = true
    if (e.route !== 'perfil') return
    const before = log.slice(0, i)
    const lastOwn = before.map((f, j) => (f.who === e.who && f.route === 'entrar' ? j : -1)).filter((j) => j >= 0).pop()
    if (e.reply === fill(replies.perfil, other(e.who).name)) mixed = true
    if (lastOwn !== undefined && e.reply === fill(replies.perfil, null)) forgot = true
    if (lastOwn !== undefined && e.reply === fill(replies.perfil, nameOf(e.who)) && before.slice(lastOwn).some((f) => f.who !== e.who && f.route === 'entrar')) kept = true
  })
  const distinct = log.length >= 3 && new Set(log.map((e) => e.obj)).size === log.length
  return { shared, mixed, forgot, kept, distinct }
}
