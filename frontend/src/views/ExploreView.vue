<script setup>
import { computed, onBeforeUnmount, onMounted, ref, shallowRef, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import {
  Badge,
  Breadcrumbs,
  Button,
  Input,
  Menu,
  MenuContent,
  MenuItem,
  MenuSeparator,
  MenuSub,
  MenuSubContent,
  MenuSubTrigger,
  MenuTrigger,
  Popover,
  PopoverAnchor,
  PopoverContent,
  Skeleton,
  SkeletonText,
  StatusText,
  Tooltip,
  TrailScrubber,
} from 'elastic-ui'
import {
  ArrowDown,
  ArrowLeftRight,
  ArrowRight,
  Check,
  ChevronLeft,
  ChevronRight,
  Map as MapIcon,
  Maximize2,
  Minimize2,
  Pencil,
  Plus,
  RotateCw,
  SlidersHorizontal,
} from '@lucide/vue'
import ReaderSelection from '../components/ReaderSelection.vue'
import ExploreComposer from '../components/explore/ExploreComposer.vue'
import ExploreImages from '../components/explore/ExploreImages.vue'
import ExploreMap from '../components/explore/ExploreMap.vue'
import ExplorePieceBar from '../components/explore/ExplorePieceBar.vue'
import ExploreRelated from '../components/explore/ExploreRelated.vue'
import ExploreSetup from '../components/explore/ExploreSetup.vue'
import ExploreSources from '../components/explore/ExploreSources.vue'
import ExploreViewBody from '../components/explore/ExploreViewBody.vue'
import { DEFAULT_PREFS, useExploreStore } from '../lib/explore.js'
import { exploreIcon } from '../lib/explore-icons.js'
import {
  gesturesFor,
  makePiece,
  curioFromPiece,
  pieceFromElement,
  pieceFromRange,
  pieceFromSelection,
  stripPiece as stripPiecePayload,
} from '../lib/explore-pieces.js'
import { conceptFromHref, conceptLinkFromTarget, conceptParagraph } from '../lib/explore-concepts.js'
import {
  createPrefetchScheduler,
  isIntentEvent,
  normalizeTitle,
} from '../lib/explore-prefetch.js'
import { useIdleChrome } from '../lib/idleChrome.js'
import { zoom } from '../lib/explore-zoom.js'
import { streamReader } from '../lib/reader.js'
import { exitZen, toggleZen, zen } from '../lib/zen.js'

// Explore: a topic starts from one blank field, a light setup the first time, and then one
// generated view at a time replaced in place. Every block, related item and text span is a piece
// that can be deepened, changed or marked known; the bottom input edits the selected piece or
// asks for something new. Zooming out opens the session's map and trail.
const props = defineProps({
  store: { type: Object, default: null },
  readerStream: { type: Function, default: null },
})
const route = useRoute()
const router = useRouter()
const { t } = useI18n()
const store = props.store || useExploreStore()
const state = store.state

const topicInput = ref('')
const pendingTopic = ref('')
const setupOpen = ref(false)
const setupFirst = ref(false)
const composerText = ref('')

const selectedPiece = ref(null)
const selectedAnchor = shallowRef(null)
const contextOpen = ref(false)
const contextPiece = ref(null)
const contextAnchor = shallowRef(null)
const busyPiece = ref(null)
const busyAction = ref('')
const actionError = ref('')
const lastFailedAction = ref(null)
const setupSaving = ref(false)
const setupError = ref('')
const curio = ref(null)
const scroller = ref(null)
// A door just opened: until its view arrives, the screen already shows it, named after what was
// clicked.
const arriving = ref(null)
const page = ref(null)
// The latest action: an earlier one can finish late, while the server still searches for its
// images, and must not clear what this one shows.
let actionRun = 0
// The slug behind a concept link's word, so its pre-warmed card (built per slug) is still found.
const conceptSlugs = new Map()
async function exploreReader(selection, context, options = {}) {
  if (!props.readerStream && !options.detail) {
    const warmed = await store.card({ concept: conceptSlugs.get(selection) || selection, context })
    if (warmed?.text) {
      options.onText?.(warmed.text)
      options.onTextDone?.()
      return warmed.text
    }
  }
  return (props.readerStream || streamReader)(selection, context, options)
}
const readerRunner = computed(() => exploreReader)
const headerBar = ref(null)
const { hidden: headerHidden } = useIdleChrome(zen, headerBar, zen)
const headerFade = computed(() => [
  'transition-opacity motion-reduce:transition-none',
  headerHidden.value ? 'opacity-0 duration-100' : 'duration-200',
])

// As with a note's controls and the reader's bar: in the header only where there is room beside
// the breadcrumbs; narrower screens keep the controls atop the page. In zen mode they move to
// the app's full-screen row over the faded header.
const roomyQuery = matchMedia('(min-width: 1024px)')
const hasHeaderTarget = ref(false)
const roomy = ref(false)
const onRoomy = () => {
  hasHeaderTarget.value = Boolean(
    document.getElementById('header-actions') || document.getElementById('zen-actions'),
  )
  roomy.value = roomyQuery.matches && Boolean(document.getElementById('header-actions'))
}
roomyQuery.addEventListener('change', onRoomy)

// A failed or cancelled start can leave a saved session with no views: that is the start
// screen, not an empty session waiting on a skeleton.
const showStart = computed(
  () =>
    !state.loading &&
    !state.streaming &&
    (!state.session || Object.keys(state.views).length === 0),
)
const view = computed(() => store.currentView)
const source = computed(() => store.currentSource)
const showSkeleton = computed(() => state.streaming && !source.value && !state.error)
const showStatus = computed(() => Boolean(state.status) && !state.mapOpen)
const knownViews = computed(() => store.seenViews)
const trailIds = computed(() => state.session?.trail ?? [])
const trailTitles = computed(() => {
  const titles = {}
  for (const id of trailIds.value) {
    const title = state.views[id]?.title
    if (title) titles[id] = title
  }
  return titles
})
const trailCurrent = computed(() => {
  const index = trailIds.value.indexOf(state.viewId)
  return index >= 0 ? index : Math.max(0, trailIds.value.length - 1)
})

const allGhosts = computed(() => {
  const out = []
  const seen = new Set(Object.values(state.views).map((item) => String(item.title).toLowerCase()))
  for (const item of Object.values(state.views)) {
    for (const ghost of item.ghosts ?? []) {
      const key = String(ghost.title || '').toLowerCase()
      if (!key || seen.has(key) || out.some((one) => String(one.title).toLowerCase() === key)) continue
      out.push(ghost)
      if (out.length >= 4) return out
    }
  }
  return out
})

const compareChoices = computed(() =>
  knownViews.value.filter((view) => view.id !== state.viewId && !String(view.id).startsWith('cmp:')),
)

// The way down to the view in focus: each view under the one it was opened from.
const lineage = computed(() => {
  const chain = []
  const seen = new Set()
  let id = arriving.value ? arriving.value.from : state.viewId
  while (id && state.views[id] && !seen.has(id)) {
    seen.add(id)
    chain.unshift(state.views[id])
    id = state.views[id].parent_id
  }
  return chain
})
const crumbs = computed(() => {
  const items = lineage.value.map((one) => ({ label: one.title, href: `#view:${one.id}` }))
  if (arriving.value) items.push({ label: arriving.value.title })
  else if (items.length) delete items.at(-1).href
  return items.length > 1 ? items : []
})

function openDoor({ element, title, icon }) {
  const from = state.viewId
  if (!from || !title) return
  return zoom(
    () => {
      arriving.value = { from, title, icon }
      window.scrollTo(0, 0)
    },
    { from: element, to: () => page.value },
  )
}

function doorOf(title) {
  const value = String(title).replace(/["\\]/g, '\\$&')
  return page.value?.querySelector(
    `[data-explore-related="${value}"], [data-explore-part="card"][data-explore-label="${value}"]`,
  )
}

// Going back up, the page shrinks into the card it came out of.
function travel(move) {
  if (state.streaming) return
  const leaving = view.value?.title
  if (state.mapOpen) return move()
  zoom(move, { from: page.value, to: () => leaving && doorOf(leaving) })
}

function onCrumb(event) {
  const link = event.target instanceof Element ? event.target.closest('a[href^="#view:"]') : null
  if (!link) return
  event.preventDefault()
  const id = link.getAttribute('href').slice('#view:'.length)
  travel(() => store.openView(id))
}

// The pictures the views before this one already showed, so a topic doesn't repeat its photo.
const usedImages = computed(() => {
  const trail = state.session?.trail ?? []
  const at = trail.indexOf(state.viewId)
  return trail
    .slice(0, Math.max(0, at))
    .flatMap((id) => (state.views[id]?.sources ?? []).map((source) => source.image))
    .filter(Boolean)
})

const BUSY_KEYS = {
  deeper: 'deeper',
  beside: 'beside',
  compare: 'compare',
  what_if: 'whatIf',
  rewrite: 'rewrite',
  known: 'known',
}
const busyText = computed(() => {
  const key = BUSY_KEYS[busyAction.value]
  if (!key) return t('explore.gestures.working')
  const label = t(`explore.gestures.${key}`)
  return label.endsWith('…') ? label : `${label}…`
})
const barOpen = computed(
  () =>
    Boolean(selectedPiece.value && selectedAnchor.value) &&
    !state.mapOpen &&
    !contextOpen.value &&
    !setupOpen.value,
)
const selectedGestures = computed(() =>
  gesturesFor(selectedPiece.value).filter(
    (gesture) => gesture !== 'compare' || compareChoices.value.length > 0,
  ),
)
const menuGestures = computed(() =>
  gesturesFor(contextPiece.value).filter(
    (gesture) => gesture !== 'compare' || compareChoices.value.length > 0,
  ),
)
const busyRelated = computed(() =>
  busyPiece.value?.kind === 'related' ? busyPiece.value.ref : '',
)

// Intent prefetch: hovering or keyboard-focusing a related item or ghost for 500 ms warms the
// plan in the background, once per target. It never changes what is on screen.
const prefetchScheduler = createPrefetchScheduler({
  send: (target) => store.prefetch(target.payload),
})

function relatedGesture(item) {
  return item?.relation === 'part_of' ? 'deeper' : 'beside'
}

function prefetchRelated({ item, event }) {
  if (!isIntentEvent(event) || state.streaming || !state.session || !state.viewId) return
  const title = String(item?.title || '').trim()
  if (!title) return
  const gesture = relatedGesture(item)
  prefetchScheduler.schedule({
    key: [state.session.id, state.viewId, gesture, normalizeTitle(title)].join('|'),
    payload: {
      gesture,
      fromViewId: state.viewId,
      piece: { kind: 'related', ref: title, text: title },
    },
  })
}

function prefetchGhost({ ghost, event }) {
  if (!isIntentEvent(event) || state.streaming || !state.session) return
  const title = String(ghost?.title || '').trim()
  if (!title) return
  const fromViewId = ghost.from || state.viewId || ''
  prefetchScheduler.schedule({
    key: [state.session.id, fromViewId, 'ghost', normalizeTitle(title)].join('|'),
    payload: {
      gesture: 'ghost',
      fromViewId,
      ghost: {
        title,
        icon: ghost.icon || '',
        region: ghost.region || '',
        relation: ghost.relation || 'related',
        from: ghost.from || fromViewId,
      },
    },
  })
}

function cancelPrefetch() {
  prefetchScheduler.cancel()
}

function scrollToTop() {
  window.scrollTo(0, 0)
}

// Route: /explore starts clean, /explore/:sessionId opens a saved session from the server.
watch(
  () => route.params.sessionId,
  (sessionId) => {
    if (props.store) return
    scrollToTop()
    if (sessionId) {
      if (String(state.session?.id) !== String(sessionId)) store.loadSession(String(sessionId))
    } else if (state.session) {
      store.reset()
    }
  },
  { immediate: true },
)

watch(
  () => state.session?.id,
  (sessionId) => {
    if (props.store || !sessionId) return
    if (route.name === 'explore' && String(route.params.sessionId || '') !== String(sessionId)) {
      router.replace({ name: 'explore-session', params: { sessionId: String(sessionId) } }).catch(() => {})
    }
  },
)

watch(
  () => state.viewId,
  () => {
    arriving.value = null
    scrollToTop()
    clearSelection()
    cancelPrefetch()
    contextOpen.value = false
    contextPiece.value = null
    contextAnchor.value = null
    actionError.value = ''
    lastFailedAction.value = null
  },
)

watch(
  () => state.session?.id,
  () => prefetchScheduler.reset(),
)

watch(
  () => state.loading,
  (loading) => {
    if (loading) scrollToTop()
  },
)

watch(
  () => state.mapOpen,
  (open) => {
    cancelPrefetch()
    if (open) {
      clearSelection()
      contextOpen.value = false
      contextPiece.value = null
      contextAnchor.value = null
    }
  },
)

watch(
  () => state.streaming,
  (streaming) => {
    if (streaming) cancelPrefetch()
  },
)

function startTopic(topic, prefs) {
  const clean = String(topic || '').trim()
  if (!clean) return
  clearSelection()
  composerText.value = ''
  topicInput.value = ''
  store.startTopic(clean, { ...DEFAULT_PREFS, ...(prefs || {}) })
}

async function submitTopic() {
  const clean = topicInput.value.trim()
  if (!clean) return
  store.clearError()
  await store.loadProfile()
  if (!state.hasPrefs) {
    pendingTopic.value = clean
    setupFirst.value = true
    setupOpen.value = true
    return
  }
  startTopic(clean, state.prefs)
}

function openProfile() {
  if (state.streaming) return
  pendingTopic.value = ''
  setupFirst.value = false
  setupError.value = ''
  setupOpen.value = true
}

async function onSetupSave(prefs) {
  if (setupSaving.value) return
  setupSaving.value = true
  setupError.value = ''
  try {
    const saved = await store.updatePrefs(prefs)
    setupOpen.value = false
    if (pendingTopic.value) {
      const topic = pendingTopic.value
      pendingTopic.value = ''
      startTopic(topic, saved || prefs)
    }
  } catch (error) {
    setupError.value = error?.message || t('explore.error')
  } finally {
    setupSaving.value = false
  }
}

async function onSetupSkip() {
  if (setupSaving.value) return
  const first = setupFirst.value
  setupSaving.value = true
  try {
    setupOpen.value = false
    if (first) {
      const prefs = { ...DEFAULT_PREFS, ...(state.prefs || {}) }
      if (!state.hasPrefs || !Object.keys(state.prefs || {}).length) {
        await store.updatePrefs(prefs).catch(() => {})
      }
      if (pendingTopic.value) {
        const topic = pendingTopic.value
        pendingTopic.value = ''
        startTopic(topic, prefs)
      }
    }
    pendingTopic.value = ''
  } finally {
    setupSaving.value = false
  }
}

function clearSelection() {
  selectedPiece.value = null
  selectedAnchor.value = null
}

function selectPiece(payload) {
  if (state.streaming || busyPiece.value || state.mapOpen) return
  if (!payload?.ref || !payload.element) {
    clearSelection()
    return
  }
  const piece = makePiece(payload)
  clearSelection()
  contextOpen.value = false
  actionError.value = ''
  // A card is a way in: one click opens it. Every other part asks Curio about its name; the
  // other gestures stay on right-click.
  if (payload.grain === 'card' && payload.kind !== 'related' && !/^https?:/.test(payload.href || '')) {
    runAction({ kind: 'gesture', gesture: 'deeper', piece, anchor: payload.anchor || payload.element })
    return
  }
  const curio = curioFromPiece(piece, payload.anchor || payload.element)
  if (curio) onCurio(curio)
}

// A selected phrase opens Curio, like a clicked word.
function selectSpan({ text, range }) {
  if (state.streaming || busyPiece.value || contextOpen.value) return
  const clean = String(text || '').trim()
  if (!clean || !range) return
  const piece = pieceFromRange(range, clean)
  onCurio({
    text: clean.replace(/\s+/g, ' ').slice(0, 200),
    context: piece?.element?.textContent || clean,
    anchor: range,
  })
}

function conceptPiece(target) {
  const link = conceptLinkFromTarget(target)
  if (!link) return null
  const concept = conceptFromHref(link.getAttribute?.('href') ?? link.href ?? '')
  if (!concept) return null
  return makePiece({
    kind: 'span',
    grain: 'concept',
    ref: concept,
    locator: '',
    label: concept,
    text: conceptParagraph(link),
    icon: 'lightbulb',
    element: link,
  })
}

function relatedPiece(target) {
  const card = target.closest?.('[data-explore-related]')
  if (!card) return null
  const title = card.getAttribute('data-explore-related') || ''
  if (!title) return null
  const item = (store.currentRelated || []).find((one) => one.title === title) || {
    title,
    icon: '',
    relation: '',
  }
  return makePiece({
    kind: 'related',
    grain: 'card',
    ref: title,
    locator: '',
    label: title,
    text: title,
    icon: item.icon || 'lightbulb',
    element: card,
  })
}

function pieceFromTarget(target) {
  if (!target || typeof target.closest !== 'function') return null
  if (target.closest('.explore-body')) {
    const concept = conceptPiece(target)
    if (concept) return concept
    return pieceFromElement(target)
  }
  return relatedPiece(target)
}

function onContextMenu(event) {
  // Images keep the browser's own menu.
  if (event.target instanceof Element && event.target.closest('.explore-images')) {
    event.stopPropagation()
    return
  }
  const selection = window.getSelection()
  const selectedInView =
    selection && !selection.isCollapsed && targetInView(event.target)
      ? pieceFromSelection(selection)
      : null
  const piece = selectedInView || pieceFromTarget(event.target)
  if (!piece || state.streaming || busyPiece.value || state.mapOpen) {
    event.preventDefault()
    event.stopPropagation()
    return
  }
  contextPiece.value = piece
  contextAnchor.value = selectedInView?.range || piece.element || event.target
}

function targetInView(target) {
  return target instanceof Element && Boolean(target.closest('.explore-body'))
}

function onContextKeydown(event) {
  if (event.key !== 'ContextMenu' && !(event.shiftKey && event.key === 'F10')) return
  const piece = pieceFromTarget(event.target)
  if (!piece || state.streaming || busyPiece.value || state.mapOpen) {
    event.stopPropagation()
    return
  }
  contextPiece.value = piece
  contextAnchor.value = piece.element || event.target
}

async function runAction(action) {
  if (!action) return
  if (state.streaming || busyPiece.value) return
  actionError.value = ''
  lastFailedAction.value = null
  const piece = action.piece || null
  const anchor = action.anchor || null
  const door =
    action.gesture === 'deeper' || action.gesture === 'beside'
      ? { element: anchor instanceof Element ? anchor : null, title: piece?.label, icon: piece?.icon }
      : null
  // A door's progress shows on the page it opens, so nothing is marked as busy.
  const run = ++actionRun
  if (piece && !door) {
    busyPiece.value = piece
    busyAction.value = action.gesture || action.kind
    if (action.expose !== false && piece.kind !== 'related' && anchor instanceof Element) {
      selectedPiece.value = piece
      selectedAnchor.value = anchor
    }
  } else if (action.kind === 'asked' || action.kind === 'ghost' || action.kind === 'map-compare') {
    busyAction.value = action.kind === 'map-compare' ? 'compare' : action.kind
  }
  contextOpen.value = false
  contextPiece.value = null
  contextAnchor.value = null
  cancelPrefetch()
  if (door) await openDoor(door)
  try {
    if (action.kind === 'gesture' || action.kind === 'known') {
      if (action.gesture === 'known') {
        await store.toggleKnown()
      } else if (action.gesture === 'compare' && action.compareView) {
        await store.compareWith(action.compareView.id, stripPiecePayload(piece))
      } else {
        await store.step({
          gesture: action.gesture,
          ...(piece ? { piece: stripPiecePayload(piece) } : {}),
        })
      }
    } else if (action.kind === 'asked') {
      await store.step({
        gesture: 'asked',
        text: action.text,
        ...(piece ? { piece: stripPiecePayload(piece) } : {}),
      })
    } else if (action.kind === 'related') {
      const item = action.item || {}
      const title = String(item.title || '').trim()
      if (!title) return
      store.click({ key: `related:${title.toLowerCase()}`, kind: 'related', label: title })
      await openDoor({ element: anchor, title, icon: item.icon })
      await store.step({
        gesture: relatedGesture(item),
        piece: { kind: 'related', ref: title, text: title },
      })
    } else if (action.kind === 'concept-more') {
      curio.value?.close()
      store.click({ key: `concept:${String(action.concept || '').toLowerCase()}`, kind: 'concept', label: action.concept })
      await openDoor({ title: action.concept, icon: 'lightbulb' })
      await store.step({
        gesture: 'deeper',
        piece: { kind: 'span', ref: action.concept, text: action.paragraph },
      })
    } else if (action.kind === 'ask') {
      await store.answerAsk(action.option)
    } else if (action.kind === 'ghost') {
      const title = String(action.ghost?.title || '').trim()
      if (title) store.click({ key: `ghost:${title.toLowerCase()}`, kind: 'ghost', label: title })
      await store.openGhost(action.ghost)
    } else if (action.kind === 'map-compare') {
      await store.step({
        gesture: 'compare',
        from_view_id: action.fromId,
        compare_with: action.otherId,
      })
    }
    if (run !== actionRun) return
    if (state.error) {
      actionError.value = state.error
      lastFailedAction.value = action
    } else {
      actionError.value = ''
      lastFailedAction.value = null
      clearSelection()
    }
  } catch (error) {
    if (run !== actionRun) return
    actionError.value = error?.message || t('explore.error')
    lastFailedAction.value = action
  } finally {
    if (run === actionRun) {
      busyPiece.value = null
      busyAction.value = ''
      arriving.value = null
    }
  }
}

function retryAction() {
  if (!lastFailedAction.value || state.streaming || busyPiece.value) return
  runAction(lastFailedAction.value)
}

function onBarGesture(gesture, compareView = null) {
  if (!selectedPiece.value || state.streaming || busyPiece.value) return
  runAction({
    kind: 'gesture',
    gesture,
    piece: selectedPiece.value,
    anchor: selectedAnchor.value,
    compareView,
  })
}

async function openRelated({ item, event }) {
  if (state.streaming || !item?.title) return
  clearSelection()
  await runAction({ kind: 'related', item, anchor: event?.currentTarget || null, expose: false })
}

function onMenuGesture(gesture) {
  if (!contextPiece.value || state.streaming || busyPiece.value) return
  runAction({
    kind: 'gesture',
    gesture,
    piece: contextPiece.value,
    anchor: contextAnchor.value,
    fromMenu: true,
  })
}

function onMenuCompare(view) {
  if (!contextPiece.value || !view?.id || state.streaming || busyPiece.value) return
  runAction({
    kind: 'gesture',
    gesture: 'compare',
    piece: contextPiece.value,
    anchor: contextAnchor.value,
    compareView: view,
    fromMenu: true,
  })
}

// Left click: Curio on the word or place that was clicked. `concept` is the slug of an offered
// concept link, for the prediction log only; the card is about the words the person saw.
let lastCurio = { text: '', at: 0 }
function onCurio({ text, concept = '', context: paragraph, anchor }) {
  if (state.streaming || state.mapOpen) return
  const word = String(text || '').trim()
  if (!word || !anchor) return
  // A double click selects the word it just opened: one card, not two.
  const now = Date.now()
  if (word === lastCurio.text && now - lastCurio.at < 1500) return
  lastCurio = { text: word, at: now }
  clearSelection()
  if (concept) {
    conceptSlugs.set(word, concept)
    store.click({ key: `concept:${concept.toLowerCase()}`, kind: 'concept', label: word })
  }
  curio.value?.openAt({ text: word, context: paragraph, anchor })
}

async function onConceptSeeMore({ concept, paragraph }) {
  if (state.streaming || busyPiece.value) return
  clearSelection()
  await runAction({
    kind: 'concept-more',
    concept,
    paragraph,
  })
}

async function onComposerSend(text) {
  if (state.streaming || !text.trim()) return
  const piece = selectedPiece.value
  const anchor = selectedAnchor.value
  composerText.value = ''
  await runAction({
    kind: 'asked',
    text: text.trim(),
    piece,
    anchor,
    clearSelection: true,
  })
}

async function onAskAnswer(option) {
  if (state.streaming || busyPiece.value) return
  const ask = store.currentAsk
  const ref = ask?.piece
  if (ref) {
    const element = document.querySelector(`[data-explore-piece="${String(ref).replace(/["\\]/g, '\\$&')}"]`)
    const piece = makePiece({
      kind: 'block',
      grain: 'block',
      ref,
      label: ask.prompt || ref,
      text: ask.prompt || ref,
      icon: 'layers',
      element,
    })
    await runAction({ kind: 'ask', option, piece, anchor: element })
    return
  }
  clearSelection()
  await runAction({ kind: 'ask', option })
}

function stopStream() {
  store.abort()
}

function openMap() {
  if (state.streaming || !state.session) return
  store.showMap()
}
function toggleMap() {
  if (state.streaming) return
  if (state.mapOpen) store.hideMap()
  else openMap()
}
function goBack() {
  travel(() => store.back())
}
function goForward() {
  travel(() => store.forward())
}

function openFromMap(id) {
  store.openView(id)
}
function seekTrail(index) {
  const id = trailIds.value[index]
  if (id) openFromMap(id)
}
function openGhost(ghost) {
  if (state.streaming || busyPiece.value) return
  runAction({ kind: 'ghost', ghost })
}
function compareFromMap(a, b) {
  if (state.streaming || busyPiece.value) return
  runAction({ kind: 'map-compare', fromId: a, otherId: b })
}

// The map opens only by an explicit action (the map button or Escape); scrolling never leaves the
// view. Escape closes the gesture bar first and then toggles the map.
function onKeydown(event) {
  if (event.key === 'Escape') {
    if (zen.value && !event.defaultPrevented && !setupOpen.value) {
      event.preventDefault()
      exitZen()
      return
    }
    if (state.streaming) {
      event.preventDefault()
      stopStream()
      return
    }
    if (setupOpen.value) {
      event.preventDefault()
      onSetupSkip()
      return
    }
    const target = event.target
    const typing =
      target instanceof HTMLElement &&
      (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.isContentEditable)
    if (typing) return
    if (event.defaultPrevented || contextOpen.value) return
    // An open popover, Curio card or menu owns Escape: it closes itself, and the view must not
    // also clear the selection or toggle the map underneath it. The gesture bar is ours, so
    // Escape clears the selected piece and closes it.
    if (document.querySelector('[data-dismissable-layer]:not([data-explore-gesture-bar])')) return
    if (selectedPiece.value) {
      event.preventDefault()
      clearSelection()
      return
    }
    if (state.mapOpen) {
      event.preventDefault()
      store.hideMap()
      return
    }
    if (state.session && !state.streaming) {
      event.preventDefault()
      openMap()
    }
    return
  }
  if (event.altKey && event.key === 'ArrowLeft') {
    event.preventDefault()
    goBack()
  } else if (event.altKey && event.key === 'ArrowRight') {
    event.preventDefault()
    goForward()
  }
}

function onPointerDown(event) {
  const target = event.target
  if (!(target instanceof Element)) return
  if (!selectedPiece.value) return
  if (
    target.closest(
      '.explore-composer, .explore-menu, .explore-related, [data-explore-piece], [data-selection-owner], [data-elastic-popover]',
    )
  ) {
    return
  }
  clearSelection()
}

onMounted(() => {
  onRoomy()
  store.loadProfile()
  window.addEventListener('keydown', onKeydown)
  window.addEventListener('pointerdown', onPointerDown, { capture: true })
})

onBeforeUnmount(() => {
  roomyQuery.removeEventListener('change', onRoomy)
  exitZen()
  prefetchScheduler.cancel()
  window.removeEventListener('keydown', onKeydown)
  window.removeEventListener('pointerdown', onPointerDown, { capture: true })
  store.abort()
})

</script>

<template>
  <div ref="scroller" class="explore relative min-h-[calc(100dvh-var(--page-header-height,0px))]">
    <!-- First run: one blank field, no suggestions. -->
    <div
      v-if="showStart"
      class="flex min-h-[calc(100dvh-var(--page-header-height,0px))] items-center px-[6vw]"
    >
      <div class="flex w-full flex-col gap-8 pb-24 text-center">
        <h1 class="m-0 text-balance text-[clamp(2rem,4.5vw,3.5rem)] leading-[1.05] font-semibold tracking-tight text-fg">
          {{ t('explore.startTitle') }}
        </h1>
        <form
          class="mx-auto flex w-full max-w-md items-center gap-1 rounded-full bg-bg-muted py-1 pr-1 pl-5 text-left outline-1 outline-transparent transition-[outline-color] focus-within:outline-border-strong motion-reduce:transition-none"
          @submit.prevent="submitTopic"
        >
          <Input
            v-model="topicInput"
            bare
            class="min-w-0 flex-1 text-copy"
            :placeholder="t('explore.startPlaceholder')"
            :aria-label="t('explore.startLabel')"
            autocomplete="off"
            spellcheck="false"
            autofocus
          />
          <Button
            type="submit"
            variant="ghost"
            size="icon"
            class="size-9 shrink-0 rounded-full text-fg hover:bg-bg-inset"
            :icon="ArrowRight"
            :disabled="!topicInput.trim()"
            :aria-label="t('explore.startAction')"
            :title="t('explore.startAction')"
          />
        </form>
        <StatusText v-if="state.error" :text="state.error" error class="text-label" />
      </div>
    </div>

    <template v-else>
      <!-- The same row as the reader and writing a note: in the app's header, or over the faded
           header in full screen. Narrow screens keep it atop the page. -->
      <div
        :class="
          !zen && (!roomy || !hasHeaderTarget)
            ? ['sticky z-20 bg-bg px-4 py-2', hasHeaderTarget ? 'top-14' : 'top-0']
            : 'contents'
        "
      >
        <Teleport
          defer
          :to="zen ? '#zen-actions' : '#header-actions'"
          :disabled="!hasHeaderTarget || (!zen && !roomy)"
        >
          <div
            ref="headerBar"
            :class="[
              'flex min-w-0 items-center gap-1.5',
              zen || !roomy ? 'w-full' : undefined,
              zen && 'bg-bg',
              headerHidden ? 'pointer-events-none' : 'pointer-events-auto',
              headerFade,
            ]"
            :inert="headerHidden"
          >
            <Tooltip :content="state.mapOpen ? t('explore.backToView') : t('explore.map.open')">
              <Button
                variant="ghost"
                size="icon"
                class="size-9 rounded-xl bg-bg-muted hover:bg-bg-inset"
                :class="state.mapOpen && 'bg-bg-inset text-fg'"
                :icon="MapIcon"
                :disabled="state.streaming || !state.session"
                :aria-label="state.mapOpen ? t('explore.backToView') : t('explore.map.open')"
                :title="state.mapOpen ? t('explore.backToView') : t('explore.map.open')"
                @click="toggleMap"
              />
            </Tooltip>
            <Tooltip :content="t('explore.back')">
              <Button
                variant="ghost"
                size="icon"
                class="size-9 rounded-xl bg-bg-muted hover:bg-bg-inset"
                :icon="ChevronLeft"
                :disabled="!store.canBack || state.streaming || state.mapOpen"
                :aria-label="t('explore.back')"
                :title="t('explore.back')"
                @click="goBack"
              />
            </Tooltip>
            <Tooltip :content="t('explore.forward')">
              <Button
                variant="ghost"
                size="icon"
                class="size-9 rounded-xl bg-bg-muted hover:bg-bg-inset"
                :icon="ChevronRight"
                :disabled="!store.canForward || state.streaming || state.mapOpen"
                :aria-label="t('explore.forward')"
                :title="t('explore.forward')"
                @click="goForward"
              />
            </Tooltip>
            <Tooltip :content="t('explore.profile')">
              <Button
                variant="ghost"
                size="icon"
                class="size-9 rounded-xl bg-bg-muted hover:bg-bg-inset"
                :icon="SlidersHorizontal"
                :disabled="state.streaming || Boolean(busyPiece)"
                :aria-label="t('explore.profile')"
                :title="t('explore.profile')"
                @click="openProfile"
              />
            </Tooltip>
            <Badge
              v-if="state.session?.topic"
              variant="soft"
              size="md"
              :icon="exploreIcon('brain')"
              class="ml-1 max-w-[45vw]"
            >
              <span class="truncate">{{ state.session.topic }}</span>
            </Badge>
            <Tooltip :content="zen ? t('notes.write.zenExit') : t('notes.write.zen')">
              <Button
                variant="ghost"
                size="icon"
                class="ml-auto size-9 shrink-0 rounded-xl bg-bg-muted hover:bg-bg-inset"
                :icon="zen ? Minimize2 : Maximize2"
                :disabled="setupOpen"
                :aria-label="zen ? t('notes.write.zenExit') : t('notes.write.zen')"
                :title="zen ? t('notes.write.zenExit') : t('notes.write.zen')"
                :aria-pressed="zen"
                @click="toggleZen"
              />
            </Tooltip>
          </div>
        </Teleport>
      </div>

      <div v-if="state.loading" class="article pt-5" aria-busy="true">
        <div class="mb-6 flex items-center gap-3">
          <Skeleton class="size-12 shrink-0 rounded-2xl" />
          <Skeleton class="h-9 w-64" />
        </div>
        <Skeleton class="mb-4 h-64 w-full rounded-[var(--radius-xl)]" />
        <SkeletonText :lines="4" />
      </div>

      <template v-else>
        <!-- Map: regions, seen views, ghosts, typed edges and the trail. Kept mounted while a view
             is in focus so its viewport is still there when the map is opened again. -->
        <div
          v-if="state.session"
          v-show="state.mapOpen"
          class="relative h-[calc(100dvh-var(--page-header-height,0px)-12.5rem)] min-h-[22rem] sm:h-[calc(100dvh-var(--page-header-height,0px)-9.5rem)] sm:min-h-[26rem] w-full"
        >
          <ExploreMap
            :topic="state.session?.topic || ''"
            :regions="state.session?.regions ?? []"
            :views="knownViews"
            :ghosts="allGhosts"
            :current-id="state.viewId"
            :trail="trailIds"
            :links="state.session?.links ?? []"
            @open="openFromMap"
            @open-ghost="openGhost"
            @compare="compareFromMap"
            @prefetch-ghost="prefetchGhost"
            @prefetch-cancel="cancelPrefetch"
          />
        </div>

        <!-- Focus: one generated view at a time, replaced in place. -->
        <div v-show="!state.mapOpen" class="pb-56">
          <div ref="page" :key="view?.id || 'pending'" class="explore-page article pt-5">
            <div v-if="crumbs.length" class="mb-4 min-w-0" @click.capture="onCrumb">
              <Breadcrumbs :items="crumbs" />
            </div>
            <div v-if="actionError" class="mb-4 flex items-center gap-2">
              <StatusText :text="actionError" error class="min-w-0 flex-1 text-label" />
              <Tooltip :content="t('explore.retry')">
                <Button
                  variant="ghost"
                  size="icon"
                  class="size-8 shrink-0"
                  :icon="RotateCw"
                  :disabled="state.streaming || Boolean(busyPiece)"
                  :aria-label="t('explore.retry')"
                  :title="t('explore.retry')"
                  @click="retryAction"
                />
              </Tooltip>
            </div>
            <StatusText
              v-else-if="state.error"
              :text="state.error"
              error
              class="mb-4 text-label"
            />

            <div v-if="arriving" aria-busy="true">
              <header class="flex items-center gap-3">
                <span class="flex size-12 shrink-0 items-center justify-center rounded-2xl bg-bg-muted text-fg">
                  <component :is="exploreIcon(arriving.icon)" class="size-6" :stroke-width="1.6" aria-hidden="true" />
                </span>
                <h1 class="m-0 min-w-0 flex-1 text-[1.75rem] leading-tight font-semibold tracking-tight text-fg sm:text-[2rem]">
                  {{ arriving.title }}
                </h1>
              </header>
              <StatusText :text="t('explore.gestures.working')" working class="mt-6 text-label" />
            </div>

            <div v-else-if="!view" class="flex flex-col gap-5" aria-busy="true">
              <div class="flex items-center gap-3">
                <Skeleton class="size-12 rounded-2xl" />
                <Skeleton class="h-9 w-64" />
              </div>
              <Skeleton class="h-64 w-full rounded-[var(--radius-xl)]" />
              <SkeletonText :lines="4" />
            </div>

            <template v-else>
              <header class="flex items-center gap-3">
                <span class="flex size-12 shrink-0 items-center justify-center rounded-2xl bg-bg-muted text-fg">
                  <component :is="exploreIcon(view.icon)" class="size-6" :stroke-width="1.6" aria-hidden="true" />
                </span>
                <h1 class="m-0 min-w-0 flex-1 text-[1.75rem] leading-tight font-semibold tracking-tight text-fg sm:text-[2rem]">
                  {{ view.title }}
                </h1>
                <ExploreSources v-if="store.currentSources.length" :sources="store.currentSources" />
              </header>

              <div class="mt-6">
                <Menu context v-model:open="contextOpen" :modal="false">
                  <MenuTrigger as="div" class="flex flex-col">
                    <div
                      class="flex flex-col"
                      @contextmenu.capture="onContextMenu"
                      @keydown.capture="onContextKeydown"
                    >
                      <div v-if="showSkeleton" aria-busy="true">
                        <StatusText :text="t('explore.gestures.working')" working class="text-label" />
                      </div>

                      <ReaderSelection
                        v-else-if="source"
                        ref="curio"
                        :title="view.title"
                        :enabled="false"
                        :expandable="false"
                        :stream="readerRunner"
                      >
                        <ExploreViewBody
                          :key="view.id"
                          :source="source"
                          :streaming="state.streaming"
                          :selected-piece="selectedPiece"
                          :busy-piece="busyPiece"
                          :known="Boolean(view.known)"
                          :building="Boolean(view._building)"
                          :view-id="view.id"
                          :sources="store.currentSources"
                          :ask="store.currentAsk"
                          :disabled="state.streaming || Boolean(busyPiece)"
                          @select-piece="selectPiece"
                          @select-span="selectSpan"
                          @curio="onCurio"
                          @answer="onAskAnswer"
                        />
                        <template #actions="{ selected, context }">
                          <Tooltip :content="t('explore.concept.seeMore')">
                            <Button
                              variant="ghost"
                              size="icon"
                              class="size-7 shrink-0"
                              :icon="Plus"
                              :disabled="state.streaming || Boolean(busyPiece)"
                              :aria-label="t('explore.concept.seeMore')"
                              :title="t('explore.concept.seeMore')"
                              @click="onConceptSeeMore({ concept: selected, paragraph: context })"
                            />
                          </Tooltip>
                        </template>
                      </ReaderSelection>

                      <StatusText
                        v-if="showStatus && !showSkeleton"
                        :text="state.status"
                        working
                        class="mt-4 text-label"
                      />

                      <!-- Images and related cards go below the text, once it is written: nothing on screen moves
                           while it arrives. -->
                      <ExploreImages
                        v-if="!view._streaming"
                        :sources="store.currentSources"
                        :source="source"
                        :used="usedImages"
                      />

                      <ExploreRelated
                        v-if="!view._streaming"
                        :related="store.currentRelated"
                        :disabled="state.streaming || Boolean(busyPiece)"
                        :busy-title="busyRelated"
                        @open="openRelated"
                        @intent="prefetchRelated"
                        @cancel="cancelPrefetch"
                      />
                    </div>
                  </MenuTrigger>

                  <MenuContent
                    class="explore-menu"
                    :side-offset="4"
                    :aria-label="t('explore.gestures.label')"
                  >
                    <MenuItem
                      v-if="menuGestures.includes('deeper')"
                      :icon="ArrowDown"
                      :disabled="state.streaming || Boolean(busyPiece)"
                      @select="onMenuGesture('deeper')"
                    >
                      {{ t('explore.gestures.deeper') }}
                    </MenuItem>
                    <MenuItem
                      v-if="menuGestures.includes('beside')"
                      :icon="ArrowRight"
                      :disabled="state.streaming || Boolean(busyPiece)"
                      @select="onMenuGesture('beside')"
                    >
                      {{ t('explore.gestures.beside') }}
                    </MenuItem>
                    <MenuSub v-if="menuGestures.includes('compare')">
                      <MenuSubTrigger :icon="ArrowLeftRight" :disabled="state.streaming || Boolean(busyPiece)">
                        {{ t('explore.gestures.compare') }}
                      </MenuSubTrigger>
                      <MenuSubContent>
                        <MenuItem
                          v-for="other in compareChoices"
                          :key="other.id"
                          :icon="exploreIcon(other.icon)"
                          :disabled="state.streaming || Boolean(busyPiece)"
                          @select="onMenuCompare(other)"
                        >
                          {{ other.title }}
                        </MenuItem>
                      </MenuSubContent>
                    </MenuSub>
                    <MenuItem
                      v-if="menuGestures.includes('what_if')"
                      :icon="SlidersHorizontal"
                      :disabled="state.streaming || Boolean(busyPiece)"
                      @select="onMenuGesture('what_if')"
                    >
                      {{ t('explore.gestures.whatIf') }}
                    </MenuItem>
                    <MenuItem
                      v-if="menuGestures.includes('rewrite')"
                      :icon="Pencil"
                      :disabled="state.streaming || Boolean(busyPiece)"
                      @select="onMenuGesture('rewrite')"
                    >
                      {{ t('explore.gestures.rewrite') }}
                    </MenuItem>
                    <MenuSeparator v-if="menuGestures.includes('known')" />
                    <MenuItem
                      v-if="menuGestures.includes('known')"
                      :icon="Check"
                      :disabled="state.streaming || Boolean(busyPiece)"
                      @select="onMenuGesture('known')"
                    >
                      {{ t('explore.gestures.known') }}
                    </MenuItem>
                  </MenuContent>
                </Menu>
              </div>

              <!-- The visible gesture bar for the selected piece (left click or text selection). -->
              <Popover :open="barOpen" :modal="false">
                <PopoverAnchor v-if="selectedAnchor" :reference="selectedAnchor" />
                <PopoverContent
                  v-if="selectedPiece"
                  side="top"
                  align="center"
                  :side-offset="10"
                  :collision-padding="12"
                  class="w-auto max-w-[min(92vw,30rem)] overflow-visible p-0"
                  data-explore-gesture-bar
                  @open-auto-focus.prevent
                  @close-auto-focus.prevent
                >
                  <ExplorePieceBar
                    :piece="selectedPiece"
                    :gestures="selectedGestures"
                    :compare-choices="compareChoices"
                    :busy="Boolean(busyPiece)"
                    :busy-text="busyText"
                    :disabled="state.streaming || Boolean(busyPiece)"
                    @gesture="onBarGesture"
                    @stop="stopStream"
                  />
                </PopoverContent>
              </Popover>
            </template>
          </div>
        </div>
      </template>

      <!-- Trail scrubber and the always-there bottom input. -->
      <div
        class="pointer-events-none fixed inset-x-0 bottom-0 z-40 flex flex-col items-center gap-2 px-4 pb-[max(1rem,env(safe-area-inset-bottom))]"
      >
        <div
          v-if="state.mapOpen && trailIds.length"
          class="explore-composer pointer-events-auto w-full max-w-[560px] rounded-full bg-surface-raised px-2"
        >
          <TrailScrubber
            :trail="trailIds"
            :titles="trailTitles"
            :current="trailCurrent"
            :label="t('explore.trail')"
            @seek="seekTrail"
          />
        </div>
        <div class="explore-composer pointer-events-auto w-full max-w-[560px]">
          <ExploreComposer
            v-model="composerText"
            :piece="selectedPiece"
            :streaming="state.streaming"
            @send="onComposerSend"
            @stop="stopStream"
            @clear-piece="clearSelection"
          />
        </div>
      </div>

    </template>

    <ExploreSetup
      :open="setupOpen"
      :prefs="state.prefs"
      :first="setupFirst"
      :saving="setupSaving"
      :error="setupError"
      @save="onSetupSave"
      @skip="onSetupSkip"
    />
  </div>
</template>

<style scoped>
.explore {
  --spatial-map-trail: #efa220;
}
.explore-page {
  min-height: 60dvh;
}
</style>

<style>
/* The door morphing into its page (see lib/explore-zoom.js). Both snapshots keep their own size,
   anchored at the top left, so nothing is stretched while the box grows. */
::view-transition-group(explore-door) {
  animation-duration: 340ms;
  animation-timing-function: cubic-bezier(0.2, 0.8, 0.2, 1);
  z-index: 1;
}
::view-transition-old(explore-door),
::view-transition-new(explore-door) {
  width: 100%;
  height: 100%;
  object-fit: none;
  object-position: left top;
  overflow: clip;
}
</style>
