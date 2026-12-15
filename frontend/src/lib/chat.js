import { routeChatExtra } from './routeContext.js'
import { computed, ref, watch } from 'vue'
import { api } from './api.js'
import { ready, session } from './auth.js'
import { flatten } from './content.js'
import { describeEnvironment } from './environment.js'
import { t } from './i18n.js'

// The titles of the pages an answer cites, for its "From: ..." line; the tree is already kept
// in the browser (content.js), so this needs no request of its own.
export function sourceTitles(ids) {
  if (!ids?.length) return ''
  const byId = new Map(flatten().map((node) => [node.id, node.title]))
  return ids.map((id) => byId.get(id)).filter(Boolean).join(', ')
}

// Whether the admin turned the chat on for this class, read once when the app shell mounts
// (App.vue): the bubble shows only then. `null` while unknown, so it shows only once we're sure.
export const chatEnabled = ref(null)
// A selection can prepare a question without sending it or filling the composer. Never persisted across accounts.
export const draft = ref('')
export const draftQuote = ref(null)

export function stageReaderQuestion(title, text, context) {
  draftQuote.value = { title: (title || '').trim(), text: text.trim(), context }
}

export function clearReaderQuestion() {
  draftQuote.value = null
}

// A failed read (a redeploy, a dropped connection) doesn't switch the chat off: what was known
// stays, and it asks again a few times, so the chat and the AI in a note don't vanish from an
// open tab until a reload.
let retry = null
export async function loadChatEnabled(attempt = 0) {
  clearTimeout(retry)
  try {
    chatEnabled.value = Boolean((await api.settings()).chat_enabled)
  } catch {
    if (chatEnabled.value === null && attempt >= 3) chatEnabled.value = false
    if (attempt < 3) retry = setTimeout(() => loadChatEnabled(attempt + 1), 2000 * 2 ** attempt)
  }
}

// The chat's state, held once for the whole app (ChatMorph is mounted once, in App.vue): whether
// it is open, the conversation so far, and whether an answer is on its way. The conversation
// is also kept in sessionStorage, so a reload (F5) keeps it but a new tab starts clean.
export const open = ref(false)
export const messages = ref([])
export const responding = ref(false)

// The page the person is on (`/node/:id`), set by the router after each navigation; null on any
// other screen. A question carries it, so "explain this" has something to point at.
let pageId = null
export function setChatPage(id) {
  pageId = Number.isInteger(id) ? id : null
}

// The live note the person is watching (`/live/:id`), the same way.
let liveId = null
export function setChatLive(id) {
  liveId = Number.isInteger(id) ? id : null
}

let nextId = 1

const STORAGE_KEY = 'kolmi.chat'
const MAX_STORED = 40
// The history the model gets: the last few turns, each cut short.
const HISTORY_MESSAGES = 6
const HISTORY_CHARS = 1500
// Whose conversation this is, so another person signing in on the same tab never sees it.
let owner = null

// Storage can be blocked or full: the chat works the same without it.
function readStored() {
  try {
    return JSON.parse(sessionStorage.getItem(STORAGE_KEY))
  } catch {
    return null
  }
}

function writeStored() {
  try {
    const stored = messages.value.slice(-MAX_STORED)
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify({ owner, nextId, messages: stored }))
  } catch {
    // ignore
  }
}

function clearStored() {
  clearTimeout(writeTimer)
  try {
    sessionStorage.removeItem(STORAGE_KEY)
  } catch {
    // ignore
  }
}

// What was waiting on the server when the page went away is not coming back: a reply with no
// text becomes the generic error, a proposal in flight goes back to waiting for a decision, and
// the local `busy` flag is reset.
function restore(m) {
  if (m.role === 'assistant' && !m.text && !m.error) {
    return { ...m, status: '', error: t('chat.error') }
  }
  if (m.streaming) m = { ...m, streaming: false }
  if (!m.proposals) return m
  const proposals = m.proposals.map((p) => ({
    ...p,
    busy: false,
    status: p.status === 'running' ? 'pending' : p.status,
  }))
  return { ...m, status: '', proposals }
}

const stored = readStored()
if (stored && Array.isArray(stored.messages)) {
  owner = stored.owner ?? null
  messages.value = stored.messages.map(restore)
  nextId = Math.max(Number(stored.nextId) || 1, ...messages.value.map((m) => m.id + 1))
}

let writeTimer
watch(
  messages,
  () => {
    clearTimeout(writeTimer)
    writeTimer = setTimeout(writeStored, 200)
  },
  { deep: true },
)

function clearConversation() {
  draft.value = ''
  draftQuote.value = null
  messages.value = []
  clearStored()
  if (open.value) greet()
}

// Follow the signed-in person: a different one (or none) means a fresh conversation. The first
// value seen after a reload is the same person, so it keeps what was restored.
watch(
  () => (ready.value ? (session.value?.user?.id ?? null) : undefined),
  (id) => {
    // `undefined` is the session not being read yet: nothing to decide.
    if (id !== undefined && id !== owner) {
      draft.value = ''
      draftQuote.value = null
      if (messages.value.length) clearConversation()
      owner = id
    }
  },
  { immediate: true },
)

// A greeting the first time the chat is shown, bubble or page, not from the model: it just says
// who it is.
export function greet() {
  if (messages.value.length === 0) {
    messages.value.push({ id: nextId++, role: 'assistant', text: t('chat.greeting'), greeting: true })
  }
}

watch(open, (isOpen) => isOpen && greet())

// The aurora follows what is going on: resting until the first message, thinking while the
// answer is on its way, settling to a quiet tint once the conversation has started.
export const settled = computed(() => messages.value.length > 0)
export const activity = computed(() => (responding.value ? 'thinking' : 'rest'))

export async function send(text) {
  const question = text.trim()
  if (!question || responding.value) return

  const history = messages.value
    .filter((m) => (m.role === 'user' || m.role === 'assistant') && m.text && !m.greeting && !m.error)
    .slice(-HISTORY_MESSAGES)
    .map((m) => ({ role: m.role, text: m.text.slice(0, HISTORY_CHARS) }))

  const picked = draftQuote.value
  const sourceContext = picked
    ? `Selected passage: "${picked.text}"\n\n${picked.context}`.slice(0, 6000)
    : ''
  draftQuote.value = null
  draft.value = ''
  messages.value.push({ id: nextId++, role: 'user', text: question })
  // `text: ''` from the start, not left out: ChatMessage only shows its "thinking" line once it
  // has a (possibly empty) text to show instead of.
  const replyId = nextId++
  messages.value.push({ id: replyId, role: 'assistant', text: '', status: t('chat.thinking'), sources: [] })
  responding.value = true

  // Found again through `messages.value`, not kept from the object just pushed: Vue only sees a
  // mutation as reactive when it goes through the array's own reactive reference, not a plain
  // object held across the await.
  try {
    const live = () => messages.value.find((m) => m.id === replyId)
    const first = live()
    if (first) {
      first.format = 'openui'
      first.streaming = true
      first.proposals = []
    }
    let failure = ''
    let finished = false
    await api.streamChat(question, history, (name, data) => {
      const reply = live()
      if (!reply) return
      if (name === 'status') {
        reply.status = data.text
        // What the model said before a tool ("I'll look at the tree...") is not the answer, and
        // glued to the program it would stop it parsing.
        reply.text = ''
      } else if (name === 'token') {
        reply.status = ''
        reply.text += data.text
      } else if (name === 'proposal') reply.proposals.push(withLocalState(data))
      else if (name === 'done') finished = true
      else if (name === 'error') failure = data.message || t('chat.error')
    }, pageId, liveId, { ...(sourceContext ? { source_context: sourceContext } : {}), ...routeChatExtra() })
    // A stream that closes without `done` was cut on the way (a network or proxy that drops
    // long connections), not finished: say so instead of leaving a blank reply.
    if (!finished && !failure) failure = t('chat.dropped')
    const reply = live()
    if (reply) {
      reply.streaming = false
      reply.status = ''
      if (failure) reply.error = failure
    }
  } catch (e) {
    const reply = messages.value.find((m) => m.id === replyId)
    if (reply) {
      reply.status = ''
      reply.streaming = false
      reply.error = e.message || t('chat.error')
    }
  } finally {
    responding.value = false
  }
}

// A proposal as the backend sends it, plus what only this browser knows: `busy` while a confirm
// or cancel is in flight, `error` after one failed, and `open` for its result (a failure opens
// by itself, so the reason is not hidden).
export function withLocalState(p) {
  return { ...p, busy: false, error: '', open: false }
}

// What ChatProposal's `state` is for a proposal: `running` is `working`, `pending` is
// `proposed`, and a failed request shows as `error`, which keeps Confirm and Cancel on offer.
export function proposalState(p) {
  if (p.busy || p.status === 'running') return 'working'
  if (p.error) return 'error'
  if (p.status === 'done') return 'done'
  if (p.status === 'cancelled') return 'cancelled'
  return 'proposed'
}

// Takes what a confirm or cancel answered. A proposal back to `pending` with a result is a
// confirm that failed: the result is the error.
function settle(p, answer) {
  p.status = answer.status
  p.args = answer.args ?? p.args
  p.result = answer.result ?? ''
  p.error = answer.status === 'pending' && answer.result ? answer.result : ''
  p.open = Boolean(p.error)
  announce(p, answer)
}

// A bug report is the one change that leaves nothing to see where it ran: the card folds away
// and the chat says nothing. Its id is also the only way to find the report again, so it goes in
// the conversation, as a line of its own under the card. The tool answers `{"id": 7, ...}`.
function announce(p, answer) {
  if (p.tool !== 'report_bug' || answer.status !== 'done') return
  let report
  try {
    report = JSON.parse(answer.result ?? '')
  } catch {
    // An answer that isn't that JSON says nothing worth a line.
    return
  }
  if (report?.id == null) return
  messages.value.push({ id: nextId++, role: 'notice', text: t('chat.bugReported', { id: report.id }) })
}

async function decide(p, request) {
  if (p.busy) return
  p.busy = true
  p.error = ''
  try {
    settle(p, await request())
  } catch (e) {
    p.error = e.message || t('chat.proposal.failed')
    p.open = true
  } finally {
    p.busy = false
  }
}

// `args` is sent only when the person changed them, as the endpoint expects.
// The model can't know the browser, so a bug report gets its environment here, at confirm time,
// the way an edit would: the backend validates and runs those args instead of the stored ones.
export function confirmProposal(p, args) {
  if (p.tool === 'report_bug') args = { ...args, environment: describeEnvironment() }
  const edited = JSON.stringify(args) !== JSON.stringify(p.args)
  return decide(p, () => api.confirmChatProposal(p.id, edited ? args : undefined))
}

export function cancelProposal(p) {
  return decide(p, () => api.cancelChatProposal(p.id))
}
