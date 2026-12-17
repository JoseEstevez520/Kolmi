import { accessToken, authReady, freshToken, isWaiting, profile, ready } from './auth.js'
import { t } from './i18n.js'

export const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export class ApiError extends Error {
  constructor(status, message) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

// A 403 may mean the person was blocked (or put back to pending) while the app was open. Ask
// who they are now; if they are no longer let in, the router's own rule sends them to the
// waiting screen at once instead of on their next navigation.
async function checkAccess() {
  try {
    const current = await request('/profile')
    if (!isWaiting(current)) return
    profile.value = current
    const { default: router } = await import('../router/index.js')
    if (router.currentRoute.value.name !== 'waiting') router.push({ name: 'waiting' })
  } catch {
    /* the original error is what the caller sees */
  }
}

// `keepalive` lets a request outlive the page, for a save as the tab closes.
async function request(path, { method = 'GET', body, keepalive = false, renewed = false } = {}) {
  // A reload draws the shell before Supabase has refreshed a stale token: wait for it.
  if (!ready.value) await authReady
  const token = await freshToken({ force: renewed })
  const headers = {}
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  if (token) headers.Authorization = `Bearer ${token}`

  let response
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
      keepalive,
    })
  } catch {
    throw new ApiError(0, t('api.unreachable'))
  }

  const text = await response.text()
  let data = null
  if (text) {
    try {
      data = JSON.parse(text)
    } catch {
      data = text
    }
  }

  // A token the server no longer takes: renew the session once and ask again.
  if (response.status === 401 && token && !renewed) {
    return request(path, { method, body, keepalive, renewed: true })
  }

  if (!response.ok) {
    const message =
      (data && typeof data === 'object' && data.detail) || response.statusText || t('api.failed')
    if (response.status === 403 && path !== '/profile') await checkAccess()
    throw new ApiError(response.status, message)
  }

  return data
}

// A file comes back as the response's body: the same session header, the bytes kept as they are.
async function fetchFile(path) {
  const token = await freshToken()
  let response
  try {
    response = await fetch(`${BASE_URL}${path}`, { headers: token ? { Authorization: `Bearer ${token}` } : {} })
  } catch {
    throw new ApiError(0, t('api.unreachable'))
  }
  if (!response.ok) {
    let detail = ''
    try {
      detail = (await response.json()).detail
    } catch {
      /* not JSON: the status text will do */
    }
    if (response.status === 403) await checkAccess()
    throw new ApiError(response.status, detail || response.statusText || t('api.failed'))
  }
  const named = /filename="([^"]+)"/.exec(response.headers.get('Content-Disposition') || '')
  return { blob: await response.blob(), name: named ? named[1] : 'kolmi.zip' }
}

// A file goes up as the request's body, with its progress reported as it goes (fetch has none).
function upload({ file, noteId = null, nodeId = null, onProgress }) {
  const query = new URLSearchParams({ name: file.name })
  if (noteId != null) query.set('note_id', noteId)
  if (nodeId != null) query.set('node_id', nodeId)
  const token = accessToken()

  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    xhr.open('POST', `${BASE_URL}/files/upload?${query}`)
    xhr.setRequestHeader('Content-Type', file.type || 'application/octet-stream')
    if (token) xhr.setRequestHeader('Authorization', `Bearer ${token}`)
    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable) onProgress?.(event.loaded / event.total)
    }
    xhr.onerror = () => reject(new ApiError(0, t('api.unreachable')))
    xhr.onload = async () => {
      let data = null
      try {
        data = JSON.parse(xhr.responseText)
      } catch {
        // Not JSON: the status says enough.
      }
      if (xhr.status >= 200 && xhr.status < 300) resolve(data)
      else {
        if (xhr.status === 403) await checkAccess()
        reject(new ApiError(xhr.status, (data && data.detail) || t('api.failed')))
      }
    }
    xhr.send(file)
  })
}

// The profile photo goes up as the request's body, like a file; removing it has none.
async function avatar(method, blob) {
  const token = await freshToken()
  const headers = {}
  if (token) headers.Authorization = `Bearer ${token}`
  if (blob) headers['Content-Type'] = blob.type
  let response
  try {
    response = await fetch(`${BASE_URL}/profile/avatar`, { method, headers, body: blob })
  } catch {
    throw new ApiError(0, t('api.unreachable'))
  }
  let data = null
  try {
    data = await response.json()
  } catch {
    // Not JSON: the status says enough.
  }
  if (!response.ok) {
    if (response.status === 403) await checkAccess()
    throw new ApiError(response.status, (data && data.detail) || t('api.failed'))
  }
  return data
}

export const api = {
  notifications: () => request('/notifications'),
  getProfile: () => request('/profile'),
  setAvatar: (blob) => avatar('POST', blob),
  removeAvatar: () => avatar('DELETE'),

  register: ({ code, name, setupToken }) =>
    request('/register', { method: 'POST', body: { code, name, setup_token: setupToken || null } }),
  doctor: () => request('/doctor'),

  // The class's people (admin): who they are, their role and whether they were let in. A change
  // answers with the updated row; one that would leave the class with no active admin is a 409.
  users: () => request('/users'),

  setUserRole: ({ userId, role }) =>
    request('/users/role', { method: 'POST', body: { user_id: userId, role } }),

  setUserStatus: ({ userId, status }) =>
    request('/users/status', { method: 'POST', body: { user_id: userId, status } }),

  deleteUser: ({ userId }) => request('/users/delete', { method: 'POST', body: { user_id: userId } }),

  // Your own account: it answers for anyone, whether let in or not, so a person who is waiting
  // (or blocked) can still leave. An admin who is the last one of the class gets a 409.
  updateMyName: ({ name }) => request('/profile/name', { method: 'POST', body: { name } }),

  deleteMyAccount: () => request('/profile/delete', { method: 'POST' }),

  // Personal tokens for connecting your own AI over the MCP. `createToken` is the only answer that
  // carries the token itself; the list never does.
  createToken: ({ name }) => request('/tokens', { method: 'POST', body: { name } }),

  tokens: () => request('/tokens'),

  revokeToken: ({ tokenId }) => request('/tokens/revoke', { method: 'POST', body: { token_id: tokenId } }),

  createNote: ({ content, format = 'text', nodeId = null, forFiles = false, keepalive }) =>
    request('/notes', {
      method: 'POST',
      body: { content, format, node_id: nodeId, for_files: forFiles },
      keepalive,
    }),

  updateNote: ({ noteId, content, format = 'markdown', nodeId = null, keepalive }) =>
    request('/notes/update', {
      method: 'POST',
      body: { note_id: noteId, content, format, node_id: nodeId },
      keepalive,
    }),

  myNotes: () => request('/notes/mine'),

  // Only while the note is pending; its files go with it.
  deleteNote: ({ noteId }) => request('/notes/delete', { method: 'POST', body: { note_id: noteId } }),

  // Report a problem with the app; it is judged in the background. myBugReports shows where
  // each of the person's reports ended up.
  reportBug: ({ title, body, page_path, environment }) =>
    request('/bugs', { method: 'POST', body: { title, body, page_path, environment } }),
  myBugReports: () => request('/bugs/mine'),
  // The admin's queue of every report.
  adminBugReports: () => request('/bugs/reports'),
  fileBugReport: ({ id }) => request('/bugs/file', { method: 'POST', body: { id } }),
  discardBugReport: ({ id, reason }) => request('/bugs/discard', { method: 'POST', body: { id, reason } }),

  // Live notes: one person writes during a class and the rest watch. `liveNote` with `since`
  // (the updated_at already held) answers `{unchanged: true}` while nothing changed.
  liveNotes: () => request('/live'),
  liveNote: ({ id, since = null }) => {
    const query = new URLSearchParams({ id })
    if (since) query.set('since', since)
    return request(`/live/note?${query}`)
  },
  startLiveNote: ({ title = null, noteId = null, content = null, shared = false } = {}) =>
    request('/live/start', { method: 'POST', body: { title, note_id: noteId, content, shared } }),
  saveLiveNote: ({ id, content, shared, title, keepalive }) => {
    const body = { id }
    if (content !== undefined) body.content = content
    if (shared !== undefined) body.shared = shared
    if (title !== undefined) body.title = title
    return request('/live/save', { method: 'POST', body, keepalive })
  },
  endLiveNote: ({ id }) => request('/live/end', { method: 'POST', body: { id } }),
  deleteLiveNote: ({ id }) => request('/live/delete', { method: 'POST', body: { id } }),

  // Browsing: the whole tree, and one node with its children (and, for a page,
  // its text).
  nodes: () => request('/nodes'),

  reportPieceFailure: (body) => request('/page/piece-failure', { method: 'POST', body }),
  pageWork: (nodeId) => request(`/node/work?node_id=${encodeURIComponent(nodeId)}`),
  node: (nodeId) => request(`/node?node_id=${encodeURIComponent(nodeId)}`),

  // Admin, the AI log: the passes, what the AI did with each note or page, and
  // the notes students have left.
  adminPasses: ({ limit = 20 } = {}) => request(`/passes?limit=${encodeURIComponent(limit)}`),
  // Whether the latest passes all failed: since when, why and the notes waiting.
  passHealth: () => request('/passes/health'),

  adminAiLog: ({ passId = null, since = null, limit = 100 } = {}) => {
    const query = new URLSearchParams()
    if (passId != null) query.set('pass_id', passId)
    if (since) query.set('since', since)
    query.set('limit', limit)
    return request(`/ai-log?${query}`)
  },

  adminNotes: ({ status = null, nodeId = null } = {}) => {
    const query = new URLSearchParams()
    if (status) query.set('status', status)
    if (nodeId != null) query.set('node_id', nodeId)
    const suffix = query.toString()
    return request(`/notes${suffix ? `?${suffix}` : ''}`)
  },

  // The class settings: the class language, the one the AI writes the shared notes and pages
  // in, the pass's schedule and the timetable's shape (days, hours, breaks). Anyone signed in
  // reads them; only an admin changes them.
  settings: () => request('/settings'),

  // Sends only what is given (JSON drops `undefined` keys), so one setting can change
  // without the rest.
  updateSettings: ({
    exportEnabled,
    classLanguage,
    passEnabled,
    passTimes,
    passDays,
    scheduleEnabled,
    scheduleDays,
    scheduleStart,
    scheduleEnd,
    scheduleBreaks,
    scheduleSessionMinutes,
    chatEnabled,
    chatDailyLimit,
    signupsNeedApproval,
  }) =>
    request('/settings', {
      method: 'POST',
      body: {
        export_enabled: exportEnabled,
        class_language: classLanguage,
        pass_enabled: passEnabled,
        pass_times: passTimes,
        pass_days: passDays,
        schedule_enabled: scheduleEnabled,
        schedule_days: scheduleDays,
        schedule_start: scheduleStart,
        schedule_end: scheduleEnd,
        schedule_breaks: scheduleBreaks,
        schedule_session_minutes: scheduleSessionMinutes,
        chat_enabled: chatEnabled,
        chat_daily_limit: chatDailyLimit,
        signups_need_approval: signupsNeedApproval,
      },
    }),

  // Admin: start the pass now. It answers at once, `started` or `already_running`.
  runPass: () => request('/pass/run', { method: 'POST' }),

  // Ask the hive a question; it answers from the class's own content, with the pages it used.
  // Routes: guided courses. The server decides what is open; these only carry the calls.
  listRoutes: () => request('/routes'),
  getRoute: (routeId) => request(`/route?route_id=${encodeURIComponent(routeId)}`),
  getRoutePage: (pageId) => request(`/route/page?page_id=${encodeURIComponent(pageId)}`),
  postRouteResult: ({ pageId, exerciseId, correct, usedAssistant = false }) =>
    request('/route/result', {
      method: 'POST',
      body: { page_id: pageId, exercise_id: exerciseId, correct, used_assistant: usedAssistant },
    }),
  completeRoutePage: (pageId) => request('/route/complete', { method: 'POST', body: { page_id: pageId } }),
  addRouteVideo: ({ nodeId, fileId, title, durationSeconds }) =>
    request('/route/videos/add', {
      method: 'POST',
      body: {
        node_id: nodeId,
        file_id: fileId,
        ...(title ? { title } : {}),
        ...(durationSeconds != null ? { duration_seconds: durationSeconds } : {}),
      },
    }),
  // Lesson videos made from a course node: plan, queue the render, follow it, and place a
  // finished one on the node. Nothing but publish places it.
  planEducationalVideo: ({ nodeId, instruction = '', subject = 'general' }) =>
    request('/plan_educational_video', {
      method: 'POST',
      body: { node_id: nodeId, ...(instruction ? { instruction } : {}), subject },
    }),
  renderEducationalVideo: (jobId) =>
    request('/render_educational_video', { method: 'POST', body: { job_id: jobId } }),
  getVideoJob: (jobId) => request(`/video/job?job_id=${encodeURIComponent(jobId)}`),
  publishEducationalVideo: ({ jobId, nodeId }) =>
    request('/publish_educational_video', {
      method: 'POST',
      body: { job_id: jobId, node_id: nodeId },
    }),
  getRouteLeaderboard: (routeId) => request(`/route/leaderboard?route_id=${encodeURIComponent(routeId)}`),
  // The course generator: start one and follow it.
  createCourse: ({ request: text, settings }) => request('/course/create', { method: 'POST', body: { request: text, settings } }),
  getCourseRun: (runId) => request(runId ? `/course/run?run_id=${encodeURIComponent(runId)}` : '/course/run'),
  // The first steps (a first note, connecting an AI) are offered once; the instance's MCP address and
  // whether chat apps can sign in over OAuth.
  finishFirstRun: () => request('/profile/first-run', { method: 'PUT' }),
  mcpConnection: () => request('/mcp-connection'),
  setLeaderboard: (enabled) => request('/profile/leaderboard', { method: 'PUT', body: { enabled } }),

  askChat: (question, history = [], nodeId = null, liveId = null) =>
    request('/chat', { method: 'POST', body: { question, history, node_id: nodeId, live_id: liveId } }),

  // The same question as a stream of server-sent events (`status`, `token`, `proposal`, `done`,
  // `error`), each handed to `onEvent(name, data)`. Read with `fetch`, as `EventSource` can't
  // send the session header. A refusal before the stream starts (limit, chat off) throws.
  // `extra` asks from a note: { mode: 'note_ask' | 'note_complete', note }.
  // `extra.signal` (an AbortSignal) stops it: it then ends quietly with what arrived.
  async streamChat(question, history, onEvent, nodeId = null, liveId = null, extra = {}) {
    const { signal, ...more } = extra
    const token = await freshToken()
    let response
    try {
      response = await fetch(`${BASE_URL}/chat/stream`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: JSON.stringify({ question, history, node_id: nodeId, live_id: liveId, ...more }),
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
      if (response.status === 403) await checkAccess()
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
      const events = pending.split('\n\n')
      pending = events.pop() ?? ''
      for (const raw of events) {
        let name = 'message'
        let data = ''
        let named = false
        for (const line of raw.split('\n')) {
          if (line.startsWith('event:')) {
            name = line.slice(6).trim()
            named = true
          } else if (line.startsWith('data:')) data += line.slice(5).trim()
        }
        // A block of only comment lines (the server's keep-alive ping) is no event.
        if (!named && !data) continue
        try {
          onEvent(name, data ? JSON.parse(data) : {})
        } catch {
          /* a malformed event is skipped */
        }
      }
    }
  },

  // An admin's first steps: where the instance stands, and the class code for the invite link.
  firstSteps: () => request('/first-steps'),

  // A change the chat proposed: confirm it (with `args` only when the person edited them) or
  // cancel it. Both answer with the proposal, as /chat lists it.
  confirmChatProposal: (proposalId, args) => {
    const body = { proposal_id: proposalId }
    if (args !== undefined) body.args = args
    return request('/chat/confirm', { method: 'POST', body })
  },

  cancelChatProposal: (proposalId) =>
    request('/chat/cancel', { method: 'POST', body: { proposal_id: proposalId } }),

  // The timetable's slots. Anyone signed in reads them; only an admin writes them.
  scheduleEvents: () => request('/schedule/events'),

  createScheduleEvent: ({ nodeId, day, startTime, endTime, title, detail, color }) => {
    const body = { node_id: nodeId, day, start_time: startTime, end_time: endTime }
    if (title !== undefined) body.title = title
    if (detail !== undefined) body.detail = detail
    if (color !== undefined) body.color = color
    return request('/schedule/events', { method: 'POST', body })
  },

  updateScheduleEvent: ({ eventId, ...patch }) =>
    request('/schedule/events/update', {
      method: 'POST',
      body: {
        event_id: eventId,
        node_id: patch.nodeId,
        day: patch.day,
        start_time: patch.startTime,
        end_time: patch.endTime,
        title: patch.title,
        detail: patch.detail,
        color: patch.color,
      },
    }),

  deleteScheduleEvent: ({ eventId }) =>
    request('/schedule/events/delete', { method: 'POST', body: { event_id: eventId } }),

  // Admin, the tree. The backend stores whatever fields it is given, so a node
  // is created with its icon, colour and home flag from the start.
  createNode: ({ parentId = null, kind, title, description, icon, color, onHome }) => {
    const body = { parent_id: parentId, kind, title }
    if (description !== undefined) body.description = description
    if (icon !== undefined) body.icon = icon
    if (color !== undefined) body.color = color
    if (onHome !== undefined) body.on_home = onHome
    return request('/node', { method: 'POST', body })
  },

  updateNode: ({ nodeId, ...patch }) =>
    request('/node/update', { method: 'POST', body: { node_id: nodeId, ...patch } }),

  moveNode: ({ nodeId, parentId = null }) =>
    request('/node/move', { method: 'POST', body: { node_id: nodeId, parent_id: parentId } }),

  reorderNodes: ({ ids }) => request('/node/reorder', { method: 'POST', body: { ids } }),

  deleteNode: ({ nodeId }) =>
    request('/node/delete', { method: 'POST', body: { node_id: nodeId } }),

  // A page's earlier versions (admin): a preview of each, newest first, and putting one back.
  pageVersions: (nodeId) => request(`/page/versions?node_id=${encodeURIComponent(nodeId)}`),

  restoreVersion: (versionId) =>
    request('/page/versions/restore', { method: 'POST', body: { version_id: versionId } }),

  // Files: on a page (admin) or on a note (its author). Upload and delete change them; a
  // download is a short-lived link, asked for at the click.
  uploadFile: upload,

  noteFiles: (noteId) => request(`/files?note_id=${encodeURIComponent(noteId)}`),

  deleteFile: (fileId) => request('/files/delete', { method: 'POST', body: { file_id: fileId } }),

  fileLink: (fileId) => request(`/files/download?file_id=${encodeURIComponent(fileId)}`),
  // A video's signed link lasts an hour, so seeking does not break while it plays.
  videoLink: (fileId) => request(`/files/watch?file_id=${encodeURIComponent(fileId)}`),

  // The shared pages as a zip of Markdown files: all of them, or the ones under a section.
  exportNotes: () => fetchFile('/exports/notes'),
  exportPages: (nodeId = null) => fetchFile(nodeId == null ? '/export' : `/export?node_id=${encodeURIComponent(nodeId)}`),
}
