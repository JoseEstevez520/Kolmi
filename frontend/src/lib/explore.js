import { computed, reactive } from 'vue'
import { BASE_URL, ApiError, request } from './api.js'
import { freshToken } from './auth.js'
import { t } from './i18n.js'

// Explore's API, its streamed SSE path and the state of one session. The screen replaces a view
// in place, so every view is kept in a cache by id: going back, forward or jumping from the map
// is instant. `createExploreStore` takes a transport so the dev gallery can run the same screen
// against a fixture, with the stream simulated and no backend.

export const DEFAULT_PREFS = { fmt: 'visual', depth: 2, pace: 'steady', known: [] }

export const RELATION_LABEL = {
  part_of: 'part of',
  leads_to: 'leads to',
  causes: 'causes',
  example_of: 'example of',
  contrasts: 'contrasts with',
  precedes: 'precedes',
  used_in: 'used in',
  related: 'related',
}

const emptyView = (id, extra = {}) => ({
  id,
  session_id: null,
  parent_id: null,
  edge: null,
  title: '',
  icon: '',
  region: '',
  summary: '',
  source: '',
  sources: [],
  related: [],
  ghosts: [],
  known: false,
  position: null,
  _streaming: true,
  ...extra,
})

// Reads an SSE response the same way the chat does: `data:` lines carry JSON, and the event's
// kind is its `type` field (the explore stream names every payload) or, as a fallback, an SSE
// `event:` line. A refusal before the stream starts throws an ApiError with the server's detail.
export async function streamExplore(params, onEvent, signal) {
  const token = await freshToken()
  let response
  try {
    response = await fetch(`${BASE_URL}/explore/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Accept: 'text/event-stream',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify(params),
      signal,
    })
  } catch {
    if (signal?.aborted) return
    throw new ApiError(0, t('api.unreachable'))
  }
  if (!response.ok || !response.body) {
    let detail = ''
    try {
      detail = (await response.json()).detail
    } catch {
      /* no body */
    }
    throw new ApiError(response.status, (typeof detail === 'string' && detail) || t('api.failed'))
  }
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader()
  let pending = ''
  for (;;) {
    let chunk
    try {
      chunk = await reader.read()
    } catch (e) {
      if (signal?.aborted) return
      throw e
    }
    const { done, value } = chunk
    if (done) break
    pending += value
    const blocks = pending.split(/\r?\n\r?\n/)
    pending = blocks.pop() ?? ''
    for (const raw of blocks) {
      let name = 'message'
      let data = ''
      let named = false
      for (const line of raw.split(/\r?\n/)) {
        if (line.startsWith('event:')) {
          name = line.slice(6).trim()
          named = true
        } else if (line.startsWith('data:')) {
          const piece = line.slice(5)
          data += (data ? '\n' : '') + piece.replace(/^ /, '')
        }
      }
      if (!named && !data) continue
      let payload
      try {
        payload = data ? JSON.parse(data) : {}
      } catch {
        // A malformed event is skipped, as in the chat.
        continue
      }
      const type = payload?.type || name
      try {
        onEvent(type, payload)
      } catch (e) {
        console.error('explore event handler failed', e)
      }
    }
  }
}

// The action registry mounts each action at `/<action_name>` unless it sets a path; accept the
// slash-style explore paths as a fallback too so the screen talks to whichever convention the
// backend uses. A real failure (not a missing route) is rethrown as is.
async function requestEither(primary, alternate, options) {
  try {
    return await request(primary, options)
  } catch (error) {
    if (error instanceof ApiError && (error.status === 404 || error.status === 405)) {
      return request(alternate, options)
    }
    throw error
  }
}

export const liveTransport = {
  sessions: () => requestEither('/explore_sessions', '/explore/sessions'),
  session: (id) => {
    const query = `session_id=${encodeURIComponent(id)}`
    return requestEither(`/explore_session?${query}`, `/explore/session?${query}`)
  },
  start: (params, onEvent, signal) => streamExplore({ ...params, gesture: 'start' }, onEvent, signal),
  step: (params, onEvent, signal) => streamExplore(params, onEvent, signal),
  known: ({ view_id, known }) =>
    requestEither('/explore_known', '/explore/known', { method: 'POST', body: { view_id, known } }),
  prefs: (prefs) =>
    requestEither('/explore_prefs', '/explore/prefs', { method: 'POST', body: { prefs } }),
  remove: (session_id) =>
    requestEither('/explore_delete', '/explore/delete', { method: 'POST', body: { session_id } }),
}

const escapeRegExp = (value) => String(value).replace(/[.*+?^${}()|[\]\\]/g, '\\$&')

// The span of one statement in an OpenUI Lang source: from `name =` to the next top-level
// statement assignment. Used while a replacement statement streams, so the rest of the view
// stays in place and only that piece changes.
function statementSpan(source, name) {
  if (!source || !name) return null
  const match = new RegExp(`^\\s*${escapeRegExp(name)}\\s*=`, 'm').exec(source)
  if (!match) return null
  const start = match.index + (match[0].length - match[0].trimStart().length)
  const rest = source.slice(match.index + match[0].length)
  const next = /\n(?=[A-Za-z_$][\w$]*\s*=)/.exec(rest)
  const end = next ? match.index + match[0].length + next.index : source.length
  return { start, end }
}

export function mergeStatement(base, name, chunk) {
  if (!base || !name) return chunk || base || ''
  const span = statementSpan(base, name)
  if (!span) return chunk || base
  const statement = /^\s*[A-Za-z_$][\w$]*\s*=/.test(chunk || '') ? chunk : `${name} = ${chunk || ''}`
  return `${base.slice(0, span.start)}${statement}${base.slice(span.end)}`
}

export function createExploreStore(transport = liveTransport) {
  const state = reactive({
    session: null,
    viewId: null,
    views: {},
    history: [],
    index: -1,
    streaming: false,
    live: null,
    status: '',
    error: '',
    loading: false,
    mapOpen: false,
    prefs: {},
    _controller: null,
  })

  const currentView = computed(() => (state.viewId ? state.views[state.viewId] ?? null : null))
  const currentSource = computed(() => {
    const view = currentView.value
    if (!view) return ''
    const live = state.live
    if (live && live.viewId === view.id) {
      if (live.replaceBase != null && live.replaceRef) {
        return mergeStatement(live.replaceBase, live.replaceRef, live.source)
      }
      if (live.source) return live.source
    }
    return view.source || ''
  })
  const currentSources = computed(() => {
    const view = currentView.value
    if (!view) return []
    const all = [...(view.sources ?? [])]
    const live = state.live
    if (live && live.viewId === view.id) {
      for (const source of live.sources ?? []) {
        if (!all.some((one) => one.url === source.url && one.title === source.title)) all.push(source)
      }
    }
    return all
  })
  const currentRelated = computed(() => {
    const view = currentView.value
    if (!view) return []
    const live = state.live
    if (live && live.viewId === view.id && live.related != null) return live.related
    return view.related ?? []
  })
  const currentGhosts = computed(() => {
    const view = currentView.value
    if (!view) return []
    const live = state.live
    if (live && live.viewId === view.id && live.ghosts != null) return live.ghosts
    return view.ghosts ?? []
  })
  const canBack = computed(() => state.index > 0)
  const canForward = computed(() => state.index >= 0 && state.index < state.history.length - 1)
  const trailViews = computed(() => {
    const ids = state.session?.trail ?? []
    return ids.map((id) => state.views[id]).filter(Boolean)
  })
  const seenViews = computed(() => Object.values(state.views).filter((view) => !view._streaming))

  function abort() {
    state._controller?.abort?.()
    state._controller = null
  }

  function reset() {
    abort()
    state.session = null
    state.viewId = null
    state.views = {}
    state.history = []
    state.index = -1
    state.streaming = false
    state.live = null
    state.status = ''
    state.error = ''
    state.loading = false
    state.mapOpen = false
  }

  function enterView(id) {
    if (!id || state.viewId === id) return
    state.history = state.history.slice(0, state.index + 1)
    state.history.push(id)
    state.index = state.history.length - 1
    state.viewId = id
  }

  function noteTrail(id) {
    if (!state.session || !id) return
    if (!Array.isArray(state.session.trail)) state.session.trail = []
    if (!state.session.trail.includes(id)) state.session.trail.push(id)
  }

  async function runStream(mode, requestParams, { singleReplace = false } = {}) {
    if (state.streaming) return
    const before = {
      session: state.session,
      viewId: state.viewId,
      history: [...state.history],
      index: state.index,
      trail: state.session?.trail ? [...state.session.trail] : [],
    }
    const controller = new AbortController()
    state._controller = controller
    state.streaming = true
    state.error = ''
    state.status = ''
    state.mapOpen = false
    const live = reactive({
      viewId: null,
      source: '',
      replaceBase: null,
      replaceRef: null,
      sources: [],
      related: null,
      ghosts: null,
      summary: '',
      plan: null,
    })
    state.live = live
    let finished = false
    let failure = ''
    let newViewId = null

    const onEvent = (type, data) => {
      if (controller.signal.aborted) return
      if (type === 'session') {
        const session = data.session
        if (!session) return
        state.session = { ...session, trail: Array.isArray(session.trail) ? [...session.trail] : [] }
        state.prefs = { ...(session.prefs || {}) }
        state.views = {}
        state.history = []
        state.index = -1
        state.viewId = null
        return
      }
      if (type === 'plan') {
        const plan = data.view
        if (!plan?.id) return
        const same = state.viewId === plan.id && Boolean(state.views[plan.id])
        if (!same) {
          if (!state.views[plan.id]) {
            state.views[plan.id] = emptyView(plan.id, {
              session_id: state.session?.id ?? null,
              parent_id: plan.parent_id ?? null,
              edge: plan.edge ?? null,
              title: plan.title || '',
              icon: plan.icon || '',
              region: plan.region || '',
            })
          }
          enterView(plan.id)
          noteTrail(plan.id)
          newViewId = plan.id
        } else {
          const view = state.views[plan.id]
          if (plan.title) view.title = plan.title
          if (plan.icon) view.icon = plan.icon
          if (plan.region != null) view.region = plan.region
          if (plan.parent_id != null) view.parent_id = plan.parent_id
          if (plan.edge != null) view.edge = plan.edge
        }
        const view = state.views[plan.id]
        view._streaming = true
        live.viewId = plan.id
        live.plan = plan
        if (singleReplace && same) {
          live.replaceBase = view.source || ''
          live.replaceRef = requestParams.piece?.ref || null
        }
        return
      }
      if (type === 'status') {
        state.status = data.text || ''
        return
      }
      if (type === 'source') {
        const source = data.source
        if (!source) return
        if (!live.sources.some((one) => one.url === source.url && one.title === source.title)) {
          live.sources.push(source)
        }
        return
      }
      if (type === 'token') {
        live.source += data.text || ''
        state.status = ''
        return
      }
      if (type === 'meta') {
        if (Array.isArray(data.related)) live.related = data.related
        if (Array.isArray(data.ghosts)) live.ghosts = data.ghosts
        if (typeof data.summary === 'string') live.summary = data.summary
        if (live.viewId && state.views[live.viewId]) {
          const view = state.views[live.viewId]
          if (live.related != null) view.related = live.related
          if (live.ghosts != null) view.ghosts = live.ghosts
          if (live.summary) view.summary = live.summary
        }
        return
      }
      if (type === 'done') {
        finished = true
        const answer = data.view
        if (answer?.id) {
          const previous = state.views[answer.id] ?? emptyView(answer.id)
          state.views[answer.id] = {
            ...previous,
            ...answer,
            sources: Array.isArray(answer.sources) ? answer.sources : previous.sources ?? [],
            related: Array.isArray(answer.related) ? answer.related : previous.related ?? [],
            ghosts: Array.isArray(answer.ghosts) ? answer.ghosts : previous.ghosts ?? [],
            _streaming: false,
          }
          if (state.viewId !== answer.id) {
            enterView(answer.id)
            noteTrail(answer.id)
          }
          if (live.sources.length) {
            const current = state.views[answer.id]
            for (const source of live.sources) {
              if (!current.sources.some((one) => one.url === source.url && one.title === source.title)) {
                current.sources.push(source)
              }
            }
          }
        }
        state.status = ''
        return
      }
      if (type === 'error') {
        failure = data.message || t('explore.error')
      }
    }

    try {
      if (mode === 'start') await transport.start(requestParams, onEvent, controller.signal)
      else await transport.step(requestParams, onEvent, controller.signal)
    } catch (e) {
      if (!controller.signal.aborted) failure = e?.message || t('explore.error')
    }

    if (controller.signal.aborted) {
      if (newViewId && newViewId !== before.viewId) {
        delete state.views[newViewId]
      }
      state.streaming = false
      state.live = null
      state.status = ''
      state._controller = null
      return
    }

    if (!finished && !failure) failure = t('explore.dropped')
    if (failure) {
      state.error = failure
      if (newViewId && newViewId !== before.viewId) {
        delete state.views[newViewId]
        if (!before.session) {
          state.session = null
          state.views = {}
          state.history = []
          state.index = -1
          state.viewId = null
        } else {
          state.viewId = before.viewId
          state.history = before.history
          state.index = before.index
          if (state.session) state.session.trail = before.trail
        }
      }
    }
    for (const view of Object.values(state.views)) {
      if (view._streaming) view._streaming = false
    }
    state.streaming = false
    state.status = ''
    state.live = null
    state._controller = null
  }

  async function startTopic(topic, prefs = null) {
    if (state.streaming) return
    const clean = String(topic ?? '').trim()
    if (!clean) return
    reset()
    const payload = { topic: clean }
    if (prefs && Object.keys(prefs).length) payload.prefs = prefs
    await runStream('start', payload)
  }

  async function step(params) {
    if (state.streaming || !state.session) return
    const body = {
      session_id: state.session.id,
      from_view_id: state.viewId,
      ...params,
    }
    for (const key of Object.keys(body)) {
      if (body[key] === undefined || body[key] === null) delete body[key]
    }
    const singleReplace =
      params?.piece?.kind === 'block' &&
      Boolean(params?.piece?.ref) &&
      (params.gesture === 'what_if' || params.gesture === 'rewrite')
    await runStream('step', body, { singleReplace })
  }

  function openView(id) {
    if (!id || !state.views[id]) return
    state.mapOpen = false
    state.error = ''
    enterView(id)
  }

  function back() {
    if (!canBack.value) return
    state.mapOpen = false
    state.error = ''
    state.index -= 1
    state.viewId = state.history[state.index] ?? null
  }

  function forward() {
    if (!canForward.value) return
    state.mapOpen = false
    state.error = ''
    state.index += 1
    state.viewId = state.history[state.index] ?? null
  }

  function showMap() {
    if (!state.session) return
    state.mapOpen = true
  }

  function hideMap() {
    state.mapOpen = false
  }

  function openGhost(ghost, fromViewId = null) {
    if (!ghost) return
    return step({
      gesture: 'ghost',
      from_view_id: ghost.from || fromViewId || state.viewId,
      ghost,
    })
  }

  function compareWith(otherId, piece = null) {
    return step({
      gesture: 'compare',
      ...(piece ? { piece } : {}),
      compare_with: otherId,
    })
  }

  async function toggleKnown() {
    const view = currentView.value
    if (!view || state.streaming) return
    try {
      const answer = await transport.known({ view_id: view.id, known: !view.known })
      const updated = answer?.view
      if (updated?.id) {
        state.views[updated.id] = {
          ...(state.views[updated.id] ?? {}),
          ...updated,
          _streaming: false,
        }
      } else if (state.views[view.id]) {
        state.views[view.id].known = !view.known
      }
    } catch (e) {
      state.error = e?.message || t('explore.error')
    }
  }

  async function updatePrefs(patch) {
    const next = { ...(state.prefs || {}), ...(patch || {}) }
    state.prefs = next
    try {
      const answer = await transport.prefs(next)
      if (answer?.prefs) state.prefs = { ...next, ...answer.prefs }
    } catch (e) {
      state.error = e?.message || t('explore.error')
      throw e
    }
    return state.prefs
  }

  async function loadSession(id) {
    abort()
    reset()
    if (!id) return
    state.loading = true
    try {
      const answer = await transport.session(id)
      const session = answer?.session
      if (!session) throw new Error(t('explore.error'))
      const views = {}
      for (const view of answer.views ?? []) {
        views[view.id] = {
          ...emptyView(view.id),
          ...view,
          sources: Array.isArray(view.sources) ? view.sources : [],
          related: Array.isArray(view.related) ? view.related : [],
          ghosts: Array.isArray(view.ghosts) ? view.ghosts : [],
          _streaming: false,
        }
      }
      const trailIds = (Array.isArray(session.trail) ? session.trail : []).filter((viewId) => views[viewId])
      if (!trailIds.length && answer.views?.length) trailIds.push(answer.views[0].id)
      state.session = { ...session, trail: trailIds }
      state.prefs = { ...(session.prefs || {}) }
      state.views = views
      state.history = [...trailIds]
      state.index = state.history.length - 1
      state.viewId = trailIds.at(-1) ?? null
      state.mapOpen = false
      state.error = ''
    } catch (e) {
      state.error = e?.message || t('explore.error')
    } finally {
      state.loading = false
    }
  }

  async function listSessions() {
    return transport.sessions()
  }

  async function deleteSession(id) {
    const answer = await transport.remove(id)
    if (state.session && String(state.session.id) === String(id)) reset()
    return answer
  }

  function clearError() {
    state.error = ''
  }

  return reactive({
    state,
    transport,
    currentView,
    currentSource,
    currentSources,
    currentRelated,
    currentGhosts,
    canBack,
    canForward,
    trailViews,
    seenViews,
    reset,
    startTopic,
    step,
    openView,
    openGhost,
    compareWith,
    back,
    forward,
    showMap,
    hideMap,
    toggleKnown,
    updatePrefs,
    loadSession,
    listSessions,
    deleteSession,
    clearError,
    abort,
  })
}

// One store for the app; it survives moving away from Explore and back, and `reset` starts clean.
let shared = null
export function useExploreStore() {
  shared ??= createExploreStore(liveTransport)
  return shared
}
