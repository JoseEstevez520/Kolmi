import { computed, effectScope, isRef, reactive, watch } from 'vue'
import { BASE_URL, ApiError, request } from './api.js'
import { freshToken, session as authSession } from './auth.js'
import { t } from './i18n.js'

// Explore's API, its streamed SSE path and the state of one session. The screen replaces a view
// in place, so every view is kept in a cache by id: going back, forward or jumping from the map
// is instant. `createExploreStore` takes a transport so the dev gallery can run the same screen
// against a fixture, with the stream simulated and no backend.

export const DEFAULT_PREFS = { visual: true, depth: 'balanced', density: 'balanced', pace: 'steady', known: [] }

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

// Edges drawn on the map: every view's parent edge plus the session's revisit links, kept to
// the views that are on the map.
export function mapEdges(views = [], links = []) {
  const ids = new Set(views.map((view) => view.id))
  const edges = []
  const add = (from, to, kind) => {
    if (!from || !to || from === to || !ids.has(from) || !ids.has(to)) return
    const edgeKind = kind || 'deeper'
    edges.push({ from, to, kind: edgeKind, label: edgeKind })
  }
  for (const view of views) {
    if (view.parent_id) add(view.parent_id, view.id, view.edge || 'deeper')
  }
  for (const link of links || []) {
    if (link) add(link.from, link.to, link.kind || 'deeper')
  }
  return edges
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
  ask: null,
  _streaming: true,
  ...extra,
})

// Reads Explore's SSE stream: `data:` lines carry one JSON object each, and the event's kind is
// its `type` field (or, as a fallback, an SSE `event:` line). Chunks may split anywhere; the
// parser keeps the unfinished tail until the next one. A malformed event is skipped, as in chat.
export function createSSEParser(onEvent) {
  let pending = ''

  function emit(raw) {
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
    if (!named && !data) return
    let payload
    try {
      payload = data ? JSON.parse(data) : {}
    } catch {
      return
    }
    const type = payload?.type || name
    try {
      onEvent(type, payload)
    } catch (e) {
      console.error('explore event handler failed', e)
    }
  }

  return {
    push(chunk) {
      if (chunk == null) return
      pending += String(chunk)
      const blocks = pending.split(/\r?\n\r?\n/)
      pending = blocks.pop() ?? ''
      for (const raw of blocks) emit(raw)
    },
    flush() {
      if (pending.trim()) emit(pending)
      pending = ''
    },
  }
}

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
  const parser = createSSEParser(onEvent)
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader()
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
    parser.push(value)
  }
  parser.flush()
}

// Every Explore action is mounted by the registry at `/<action_name>`; the stream is its own
// route. Params and field names match backend/app/actions/explore.py exactly.
export const liveTransport = {
  profile: () => request('/explore_profile'),
  sessions: () => request('/explore_sessions'),
  session: (id, signal) => request(`/explore_session?session_id=${encodeURIComponent(id)}`, { signal }),
  start: (params, onEvent, signal) => streamExplore({ ...params, gesture: 'start' }, onEvent, signal),
  step: (params, onEvent, signal) => streamExplore(params, onEvent, signal),
  known: ({ view_id, known }) => request('/explore_known', { method: 'POST', body: { view_id, known } }),
  prefetch: (params) => request('/explore_prefetch', { method: 'POST', body: params }),
  card: (params) => request('/explore_card', { method: 'POST', body: params }),
  click: (params) => request('/explore_click', { method: 'POST', body: params }),
  prefs: (prefs) => request('/explore_prefs', { method: 'POST', body: { prefs } }),
  remove: (session_id) => request('/explore_delete', { method: 'POST', body: { session_id } }),
}

const escapeRegExp = (value) => String(value).replace(/[.*+?^${}()|[\]\\]/g, '\\$&')

// Whether a piece's ref names a top-level statement in this source (only then can a rewrite replace
// just that statement).
export function hasStatementRef(source, ref) {
  if (!source || !ref) return false
  return new RegExp(`^\\s*${escapeRegExp(ref)}\\s*=`, 'm').test(source)
}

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

export function createExploreStore(transport = liveTransport, options = {}) {
  const slowMs = options.slowMs ?? 10000
  const errorMs = options.errorMs ?? 4500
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
    hasPrefs: false,
    profileLoaded: false,
    slow: false,
    slowViewId: null,
    sessions: [],
    sessionsLoaded: false,
    _controller: null,
  })
  const sessionCache = new Map()
  const clone = (value) => JSON.parse(JSON.stringify(value))
  const dismissedAsks = new Set()
  let shownSince = Date.now()
  let skippedByBack = 0
  const userSource = options.userId
  const readUserId = () => {
    let id
    if (typeof userSource === 'function') id = userSource()
    else if (isRef(userSource)) id = userSource.value
    else if (userSource !== undefined) id = userSource
    else id = authSession.value?.user?.id ?? null
    return id == null || id === '' ? null : String(id)
  }
  let activeUserId = readUserId()
  const cacheKey = (id) => `${activeUserId ?? ''}:${String(id)}`
  let accountSeq = 0

  const currentView = computed(() => {
    const id = state.slow && state.slowViewId ? state.slowViewId : state.viewId
    return id ? state.views[id] ?? null : null
  })
  const currentSource = computed(() => {
    const view = currentView.value
    if (!view) return ''
    const live = state.live
    if (live && live.viewId === view.id) {
      if (live.replaceBase != null && live.replaceRef) {
        return live.source ? mergeStatement(live.replaceBase, live.replaceRef, live.source) : live.replaceBase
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
  // The current view's unanswered ask, if any. A view's ask disappears once answered or once
  // the view is left; it is never shown on another view.
  const currentAsk = computed(() => {
    const view = currentView.value
    if (!view) return null
    const ask = view.ask
    if (!ask || ask.answered) return null
    if (dismissedAsks.has(String(view.id))) return null
    const live = state.live
    if (live && live.viewId === view.id && live.ask != null) return live.ask.answered ? null : live.ask
    return ask
  })
  const canBack = computed(() => state.index > 0)
  const canForward = computed(() => state.index >= 0 && state.index < state.history.length - 1)
  const trailViews = computed(() => {
    const ids = state.session?.trail ?? []
    return ids.map((id) => state.views[id]).filter(Boolean)
  })
  const seenViews = computed(() => Object.values(state.views).filter((view) => !view._streaming))

  let errorTimer = null
  let slowTimer = null
  let streamSeq = 0
  let activeRun = null
  let loadSeq = 0
  let loadController = null

  function cancelLoad() {
    loadController?.abort?.()
    loadController = null
    loadSeq += 1
  }

  function clearSlowTimer() {
    clearTimeout(slowTimer)
    slowTimer = null
  }

  function clearError() {
    state.error = ''
    clearTimeout(errorTimer)
    errorTimer = null
  }

  function setError(message) {
    state.error = message || ''
    clearTimeout(errorTimer)
    errorTimer = null
    if (state.error && errorMs > 0) {
      errorTimer = setTimeout(() => {
        if (state.error === message) state.error = ''
      }, errorMs)
      errorTimer?.unref?.()
    }
  }

  function abort() {
    state._controller?.abort?.()
    state._controller = null
    clearSlowTimer()
  }

  function reset() {
    abort()
    activeRun = null
    cancelLoad()
    clearError()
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
    state.slow = false
    state.slowViewId = null
    dismissedAsks.clear()
    shownSince = Date.now()
    skippedByBack = 0
  }

  // A different person (or nobody) owns nothing of the previous one: no prefs, no cached
  // sessions, no list and no stream left running.
  function resetAccount() {
    accountSeq += 1
    reset()
    state.prefs = {}
    state.hasPrefs = false
    state.profileLoaded = false
    state.sessions = []
    state.sessionsLoaded = false
    sessionCache.clear()
  }

  // Detached so a store shared across the app keeps following auth after the component that
  // first asked for it unmounts.
  effectScope(true).run(() => {
    watch(
      readUserId,
      (next) => {
        if (next === activeUserId) return
        activeUserId = next
        resetAccount()
      },
      { flush: 'sync' },
    )
  })

  watch(
    () => state.viewId,
    (now, before) => {
      if (now === before) return
      if (before) {
        const old = state.views[before]
        if (old?.ask && !old.ask.answered) dismissedAsks.add(String(before))
      }
      if (now) shownSince = Date.now()
    },
    { flush: 'sync' },
  )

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
    const trail = state.session.trail
    if (trail[trail.length - 1] !== id) trail.push(id)
  }

  async function runStream(mode, requestParams, { singleReplace = false } = {}) {
    if (state.streaming) return
    clearError()
    clearSlowTimer()
    const before = {
      session: state.session ? { ...state.session, trail: [...(state.session.trail || [])] } : null,
      viewId: state.viewId,
      history: [...state.history],
      index: state.index,
      trail: state.session?.trail ? [...state.session.trail] : [],
      prefs: { ...(state.prefs || {}) },
      views: Object.fromEntries(
        Object.entries(state.views).map(([id, view]) => [
          id,
          {
            ...view,
            sources: [...(view.sources ?? [])],
            related: [...(view.related ?? [])],
            ghosts: [...(view.ghosts ?? [])],
          },
        ]),
      ),
    }
    const runToken = ++streamSeq
    activeRun = runToken
    let runSessionId = before.session?.id ?? null
    const controller = new AbortController()
    state._controller = controller
    state.streaming = true
    state.status = ''
    state.mapOpen = false
    state.slow = false
    state.slowViewId = null
    const live = reactive({
      viewId: null,
      source: '',
      replaceBase: null,
      replaceRef: null,
      sources: [],
      related: null,
      ghosts: null,
      summary: '',
      ask: null,
      plan: null,
    })
    state.live = live
    let finished = false
    let buildingId = null
    let failure = ''
    let createdViewId = null
    let tokenSeen = false

    function restoreBefore() {
      if (!before.session) {
        state.session = null
        state.views = {}
        state.history = []
        state.index = -1
        state.viewId = null
        state.prefs = { ...before.prefs }
        return
      }
      state.views = { ...before.views }
      state.session = { ...before.session, trail: [...before.trail] }
      state.viewId = before.viewId
      state.history = [...before.history]
      state.index = before.index
    }

    function clearSlow() {
      clearSlowTimer()
      state.slow = false
      state.slowViewId = null
    }

    // The backend starts an "asked" without a selected piece as a provisional new view, but
    // the orchestrator can then decide to update the current view in place. Its final plan
    // carries the current view's id instead, so the provisional view and its trail/history
    // entry have to disappear before that plan is applied.
    function dropProvisionalView(id) {
      if (!id) return
      if (!before.views[id]) delete state.views[id]
      if (state.session?.trail) {
        state.session.trail = state.session.trail.filter((viewId) => viewId !== id)
      }
      state.history = [...before.history]
      state.index = before.index
      if (state.viewId === id) state.viewId = before.viewId
      if (live.viewId === id) live.viewId = null
    }

    if (slowMs > 0) {
      slowTimer = setTimeout(() => {
        if (controller.signal.aborted || tokenSeen) return
        const goodId = before.viewId
        if (goodId && before.views[goodId]) {
          state.slow = true
          state.slowViewId = goodId
        }
      }, slowMs)
      slowTimer?.unref?.()
    }

    // A saved view can still receive late updates (the tool-backed research pass, a drawing)
    // after `done`; they only add to a view that is already in the cache, never disturb a newer
    // stream that is editing the same view.
    function applyLateView(answer) {
      if (!answer?.id) return
      const current = state.views[answer.id]
      if (!current) return
      if (state.streaming && state.live?.viewId === answer.id) {
        const merged = [...(current.sources ?? [])]
        for (const source of answer.sources ?? []) {
          if (!merged.some((one) => one.url === source.url && one.title === source.title)) merged.push(source)
        }
        current.sources = merged
        return
      }
      state.views[answer.id] = {
        ...current,
        ...answer,
        sources: Array.isArray(answer.sources) ? answer.sources : current.sources ?? [],
        related: Array.isArray(answer.related) ? answer.related : current.related ?? [],
        ghosts: Array.isArray(answer.ghosts) ? answer.ghosts : current.ghosts ?? [],
        _streaming: false,
      }
      rememberCurrentSession()
    }

    const onEvent = (type, data) => {
      if (controller.signal.aborted) return
      if (type === 'update' || type === 'visual') {
        if (type === 'visual' && state.views[data.view?.id]) state.views[data.view.id]._building = false
        applyLateView(data.view)
        return
      }
      if (activeRun !== runToken) return
      if (type === 'session') {
        const session = data.session
        if (!session) return
        runSessionId = session.id ?? runSessionId
        const same = Boolean(state.session && String(state.session.id) === String(session.id))
        const incomingTrail = Array.isArray(session.trail) ? [...session.trail] : []
        if (!same) {
          state.views = {}
          state.history = []
          state.index = -1
          state.viewId = null
          createdViewId = null
          state.prefs = { ...(session.prefs || {}) }
        }
        const trail = incomingTrail.length
          ? incomingTrail
          : same
            ? [...(state.session?.trail ?? [])]
            : []
        if (same) {
          state.session = { ...state.session, ...session, trail }
          if (state.viewId && !state.session.trail.includes(state.viewId)) {
            state.session.trail.push(state.viewId)
          }
          if (session.prefs && Object.keys(session.prefs).length) state.prefs = { ...session.prefs }
        } else {
          state.session = { ...session, trail }
        }
        return
      }
      if (type === 'plan') {
        const plan = data.view
        if (!plan?.id) return
        if (createdViewId && createdViewId !== plan.id && plan.provisional !== true) {
          dropProvisionalView(createdViewId)
          createdViewId = null
        }
        const existing = state.views[plan.id]
        const same = state.viewId === plan.id && Boolean(existing)
        if (!same) {
          if (!existing) {
            state.views[plan.id] = emptyView(plan.id, {
              session_id: state.session?.id ?? null,
              parent_id: plan.parent_id ?? null,
              edge: plan.edge ?? null,
              title: plan.title || '',
              icon: plan.icon || '',
              region: plan.region || '',
            })
            createdViewId = plan.id
          }
          enterView(plan.id)
          noteTrail(plan.id)
        }
        const view = state.views[plan.id]
        if (!view) return
        if (plan.title) view.title = plan.title
        if (plan.icon) view.icon = plan.icon
        if (plan.region) view.region = plan.region
        if (plan.parent_id != null) view.parent_id = plan.parent_id
        if (plan.edge != null) view.edge = plan.edge
        view._streaming = true
        live.viewId = plan.id
        live.plan = plan
        if (singleReplace) {
          live.replaceBase = before.views[plan.id]?.source ?? view.source ?? ''
          live.replaceRef = requestParams.piece?.ref || null
        }
        return
      }
      if (type === 'status') {
        if (state.streaming) state.status = data.text || ''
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
      if (type === 'reset') {
        live.source = ''
        return
      }
      if (type === 'token') {
        if (!tokenSeen) {
          tokenSeen = true
          clearSlow()
        }
        live.source += data.text || ''
        state.status = ''
        return
      }
      if (type === 'meta') {
        if (Array.isArray(data.related)) live.related = data.related
        if (Array.isArray(data.ghosts)) live.ghosts = data.ghosts
        if (typeof data.summary === 'string') live.summary = data.summary
        if (data.ask !== undefined) live.ask = data.ask
        if (live.viewId && state.views[live.viewId]) {
          const view = state.views[live.viewId]
          if (live.related != null) view.related = live.related
          if (live.ghosts != null) view.ghosts = live.ghosts
          if (live.summary) view.summary = live.summary
          if (data.ask !== undefined) view.ask = data.ask
        }
        return
      }
      if (type === 'done') {
        finished = true
        const answer = data.view
        if (answer?.id) {
          const previous = state.views[answer.id] ?? before.views[answer.id] ?? emptyView(answer.id)
          state.views[answer.id] = {
            ...previous,
            ...answer,
            sources: Array.isArray(answer.sources) ? answer.sources : previous.sources ?? [],
            related: Array.isArray(answer.related) ? answer.related : previous.related ?? [],
            ghosts: Array.isArray(answer.ghosts) ? answer.ghosts : previous.ghosts ?? [],
            _streaming: false,
            _building: Boolean(data.building),
          }
          if (data.building) buildingId = answer.id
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
          live.viewId = null
        }
        // The view is saved and usable now; the HTTP stream may stay open for late research
        // results or a drawing, and those arrive as `update` / `visual` above without locking
        // the screen.
        state.streaming = false
        state.status = ''
        state.live = null
        state._controller = null
        clearSlow()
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
    // The connection is closed: no piece is coming any more.
    if (buildingId && state.views[buildingId]) state.views[buildingId]._building = false
    // A session load or reset since this run began owns the state now: its late finish must not
    // restore an old snapshot or clear a newer stream's flags.
    const stillActive = () =>
      activeRun === runToken && String(state.session?.id ?? '') === String(runSessionId ?? '')
    if (!stillActive()) return
    clearSlow()

    if (controller.signal.aborted) {
      if (!finished) restoreBefore()
      for (const view of Object.values(state.views)) {
        if (view._streaming) view._streaming = false
      }
      state.streaming = false
      state.live = null
      state.status = ''
      state._controller = null
      state.slow = false
      state.slowViewId = null
      return
    }

    // Once `done` arrived the view is saved: a later transport error (the visual pass) is
    // non-fatal and must not roll back to the pre-stream snapshot.
    const fatalFailure = finished ? '' : failure || t('explore.dropped')
    if (fatalFailure) {
      restoreBefore()
      setError(fatalFailure)
    }
    for (const view of Object.values(state.views)) {
      if (view._streaming) view._streaming = false
    }
    state.streaming = false
    state.status = ''
    state.live = null
    state._controller = null
    state.slow = false
    state.slowViewId = null
    if (!fatalFailure && state.session?.id) rememberCurrentSession()
  }

  function rememberCurrentSession() {
    if (!state.session?.id) return
    const views = {}
    for (const [id, view] of Object.entries(state.views)) {
      if (view && !view._streaming) views[id] = clone(view)
    }
    sessionCache.set(cacheKey(state.session.id), clone({ session: state.session, views }))
  }

  async function loadProfile({ force = false } = {}) {
    if (state.profileLoaded && !force) {
      return { prefs: state.prefs, has_prefs: state.hasPrefs }
    }
    const seq = accountSeq
    try {
      if (typeof transport.profile === 'function') {
        const answer = await transport.profile()
        if (seq !== accountSeq) return { prefs: state.prefs, has_prefs: state.hasPrefs }
        if (answer) {
          state.prefs = { ...(answer.prefs || {}) }
          state.hasPrefs = Boolean(answer.has_prefs)
        }
      }
    } catch {
      // Defaults still let the screen start if the profile read fails.
    } finally {
      if (seq === accountSeq) state.profileLoaded = true
    }
    return { prefs: state.prefs, has_prefs: state.hasPrefs }
  }

  async function startTopic(topic, prefs = null) {
    if (state.streaming) return
    const clean = String(topic ?? '').trim()
    if (!clean) return
    reset()
    const payload = { topic: clean }
    if (prefs && Object.keys(prefs).length) payload.prefs = prefs
    await runStream('start', payload)
    if (state.session?.id) await loadSessions()
  }

  async function step(params) {
    if (state.streaming || !state.session) return
    const dwell = Math.max(0, Date.now() - shownSince)
    const body = {
      session_id: state.session.id,
      from_view_id: state.viewId,
      ...params,
    }
    if (body.dwell_ms == null && state.viewId) body.dwell_ms = dwell
    if (body.skipped_by_back == null && skippedByBack > 0) body.skipped_by_back = skippedByBack
    for (const key of Object.keys(body)) {
      if (body[key] === undefined || body[key] === null) delete body[key]
    }
    const piece = params?.piece
    const source = state.views[state.viewId]?.source || ''
    const replaceable =
      (piece?.kind === 'block' || (piece?.kind === 'span' && piece?.grain === 'text')) &&
      Boolean(piece?.ref) &&
      hasStatementRef(source, piece.ref)
    const singleReplace =
      replaceable &&
      (params.gesture === 'what_if' || params.gesture === 'rewrite' || params.gesture === 'asked')
    await runStream('step', body, { singleReplace })
  }

  function openView(id) {
    if (!id || !state.views[id]) return
    state.mapOpen = false
    clearError()
    enterView(id)
  }

  function back() {
    if (!canBack.value) return
    state.mapOpen = false
    clearError()
    skippedByBack += 1
    state.index -= 1
    state.viewId = state.history[state.index] ?? null
  }

  function forward() {
    if (!canForward.value) return
    state.mapOpen = false
    clearError()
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
    const from = ghost.from || fromViewId || state.viewId || ''
    return step({
      gesture: 'ghost',
      from_view_id: from || undefined,
      ghost: {
        title: ghost.title || '',
        icon: ghost.icon || '',
        region: ghost.region || '',
        relation: ghost.relation || 'related',
        from,
      },
    })
  }

  // Warm the orchestrator for a likely next click. Best-effort and invisible: failures leave no
  // trace on screen, and the click still generates the view normally if nothing was warmed.
  async function prefetch(params = {}) {
    if (!state.session || state.streaming) return null
    if (typeof transport.prefetch !== 'function') return null
    const body = {
      session_id: state.session.id,
      from_view_id: params.fromViewId ?? state.viewId ?? undefined,
      gesture: params.gesture,
    }
    if (params.piece) body.piece = params.piece
    if (params.ghost) body.ghost = params.ghost
    for (const key of Object.keys(body)) {
      if (body[key] === undefined || body[key] === null) delete body[key]
    }
    try {
      return await transport.prefetch(body)
    } catch {
      return null
    }
  }

  // Read a concept's pre-warmed card. A miss returns null quickly and the caller streams the
  // normal Curio answer, so prediction never delays the click.
  async function card(params = {}) {
    if (!state.session || !state.viewId) return null
    if (typeof transport.card !== 'function') return null
    const body = {
      session_id: state.session.id,
      view_id: state.viewId,
      concept: String(params.concept || ''),
      context: String(params.context || '').slice(0, 4000),
    }
    try {
      // Never let a slow card lookup hold up the Curio click: after a short wait, stream normally.
      const timeout = new Promise((resolve) => setTimeout(() => resolve(null), 350))
      return await Promise.race([
        Promise.resolve(transport.card(body)).catch(() => null),
        timeout,
      ])
    } catch {
      return null
    }
  }

  // Best-effort prediction log: what was offered is logged by the server; a click updates it.
  function click(params = {}) {
    if (!state.session || !state.viewId) return
    if (typeof transport.click !== 'function') return
    const body = {
      session_id: state.session.id,
      view_id: state.viewId,
      key: String(params.key || ''),
      kind: String(params.kind || ''),
      label: String(params.label || '').slice(0, 200),
    }
    if (!body.key) return
    try {
      Promise.resolve(transport.click(body)).catch(() => {})
    } catch {
      // invisible and best-effort
    }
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
    const seq = accountSeq
    try {
      const answer = await transport.known({ view_id: view.id, known: !view.known })
      if (seq !== accountSeq) return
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
      rememberCurrentSession()
    } catch (e) {
      if (seq === accountSeq) setError(e?.message || t('explore.error'))
    }
  }

  async function updatePrefs(patch) {
    const partial = { ...(patch || {}) }
    const seq = accountSeq
    state.hasPrefs = true
    try {
      const answer = await transport.prefs(partial)
      if (seq !== accountSeq) return state.prefs
      if (answer?.prefs && typeof answer.prefs === 'object') state.prefs = { ...answer.prefs }
      else state.prefs = { ...(state.prefs || {}), ...partial }
    } catch (e) {
      if (seq !== accountSeq) return state.prefs
      state.prefs = { ...(state.prefs || {}), ...partial }
      setError(e?.message || t('explore.error'))
      throw e
    }
    return state.prefs
  }

  async function answerAsk(option) {
    if (state.streaming || !state.session) return
    const ask = currentAsk.value
    const view = currentView.value
    if (!ask || !view) return
    const value = option?.value
    if (!Array.isArray(ask.options) || !ask.options.some((item) => item.value === value)) return
    const previous = view.ask
    const seq = accountSeq
    state.views[view.id] = { ...state.views[view.id], ask: { ...ask, answered: true } }
    await step({
      gesture: 'rewrite',
      from_view_id: view.id,
      piece: { kind: 'block', ref: ask.piece, text: ask.prompt },
      answer: { value },
    })
    if (seq !== accountSeq) return
    if (!state.error) {
      state.prefs = { ...(state.prefs || {}), [ask.axis]: value }
      state.hasPrefs = true
    } else if (state.views[view.id]) {
      state.views[view.id] = { ...state.views[view.id], ask: previous }
    }
  }

  function normalizeSessionAnswer(answer) {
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
    return { session: { ...session, trail: trailIds }, views }
  }

  function applyLoadedSession(payload) {
    state.session = payload.session
    state.prefs = { ...(payload.session.prefs || {}) }
    state.views = payload.views
    const trailIds = payload.session.trail ?? []
    state.history = [...trailIds]
    state.index = state.history.length - 1
    state.viewId = trailIds.at(-1) ?? null
    state.mapOpen = false
    clearError()
  }

  async function loadSession(id) {
    reset()
    if (!id) return
    const key = cacheKey(id)
    const cached = sessionCache.get(key)
    if (cached) {
      applyLoadedSession(clone(cached))
      return
    }
    const token = ++loadSeq
    const controller = new AbortController()
    loadController = controller
    state.loading = true
    try {
      const answer = await transport.session(id, controller.signal)
      if (token !== loadSeq) return
      const loaded = normalizeSessionAnswer(answer)
      sessionCache.set(key, clone(loaded))
      applyLoadedSession(loaded)
    } catch (e) {
      if (token !== loadSeq) return
      setError(e?.message || t('explore.error'))
    } finally {
      if (token === loadSeq) {
        loadController = null
        state.loading = false
      }
    }
  }

  async function loadSessions() {
    const seq = accountSeq
    try {
      const list = await transport.sessions()
      if (seq !== accountSeq) return state.sessions
      const next = Array.isArray(list) ? list : []
      state.sessions = next.slice().sort((a, b) => String(b?.created_at || '').localeCompare(String(a?.created_at || '')))
      state.sessionsLoaded = true
    } catch {
      // The sidebar keeps the last list it had; Explore itself still works.
    }
    return state.sessions
  }

  async function listSessions() {
    return loadSessions()
  }

  async function deleteSession(id) {
    const seq = accountSeq
    const answer = await transport.remove(id)
    if (seq !== accountSeq) return answer
    const key = cacheKey(id)
    sessionCache.delete(key)
    state.sessions = state.sessions.filter((session) => String(session.id) !== String(id))
    if (state.session && String(state.session.id) === String(id)) reset()
    return answer
  }

  return reactive({
    state,
    transport,
    currentView,
    currentSource,
    currentSources,
    currentRelated,
    currentGhosts,
    currentAsk,
    canBack,
    canForward,
    trailViews,
    seenViews,
    reset,
    loadProfile,
    startTopic,
    step,
    openView,
    openGhost,
    prefetch,
    card,
    click,
    compareWith,
    back,
    forward,
    showMap,
    hideMap,
    toggleKnown,
    updatePrefs,
    answerAsk,
    loadSession,
    loadSessions,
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
