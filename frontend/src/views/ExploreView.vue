<script setup>
import { computed, onBeforeUnmount, onMounted, ref, shallowRef, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import {
  Badge,
  Button,
  Input,
  Skeleton,
  SkeletonText,
  StatusText,
  Tooltip,
  TrailScrubber,
} from 'elastic-ui'
import {
  ArrowRight,
  ChevronLeft,
  ChevronRight,
  Map as MapIcon,
  SlidersHorizontal,
} from '@lucide/vue'
import ExploreComposer from '../components/explore/ExploreComposer.vue'
import ExploreGestureBar from '../components/explore/ExploreGestureBar.vue'
import ExploreMap from '../components/explore/ExploreMap.vue'
import ExploreRelated from '../components/explore/ExploreRelated.vue'
import ExploreSetup from '../components/explore/ExploreSetup.vue'
import ExploreSources from '../components/explore/ExploreSources.vue'
import ExploreViewBody from '../components/explore/ExploreViewBody.vue'
import { DEFAULT_PREFS, useExploreStore } from '../lib/explore.js'
import { exploreIcon } from '../lib/explore-icons.js'
import {
  createPrefetchScheduler,
  isIntentEvent,
  normalizeTitle,
} from '../lib/explore-prefetch.js'
import { motionOn } from '../lib/motion.js'

// Explore: a topic starts from one blank field, a light setup the first time, and then one
// generated view at a time replaced in place. Every block, related item and text span is a piece
// that can be deepened, changed or marked known; the bottom input edits the selected piece or
// asks for something new. Zooming out opens the session's map and trail.
const props = defineProps({
  store: { type: Object, default: null },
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
const selectedBlockRef = ref(null)
const gestureOpen = ref(false)
const anchor = shallowRef(null)
const scroller = ref(null)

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

const gestureAnchor = computed(() => anchor.value)

// Intent prefetch: hovering or keyboard-focusing a related item or ghost for 500 ms warms the
// plan in the background, once per target. It never changes what is on screen.
const prefetchScheduler = createPrefetchScheduler({
  send: (target) => store.prefetch(target.payload),
})

function prefetchRelated({ item, event }) {
  if (!isIntentEvent(event) || state.streaming || !state.session || !state.viewId) return
  const title = String(item?.title || '').trim()
  if (!title) return
  prefetchScheduler.schedule({
    key: [state.session.id, state.viewId, 'beside', normalizeTitle(title)].join('|'),
    payload: {
      gesture: 'beside',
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

// Route: /explore starts clean, /explore/:sessionId opens a saved session from the server.
watch(
  () => route.params.sessionId,
  (sessionId) => {
    if (props.store) return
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
    clearSelection()
    cancelPrefetch()
  },
)

watch(
  () => state.session?.id,
  () => prefetchScheduler.reset(),
)

watch(
  () => state.mapOpen,
  (open) => {
    cancelPrefetch()
    if (open) clearSelection()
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
  setupOpen.value = true
}

async function onSetupSave(prefs) {
  setupOpen.value = false
  const saved = await store.updatePrefs(prefs).catch(() => prefs)
  if (pendingTopic.value) {
    const topic = pendingTopic.value
    pendingTopic.value = ''
    startTopic(topic, saved || prefs)
  }
}

async function onSetupSkip() {
  const first = setupFirst.value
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
}

function anchorForElement(element) {
  return { getBoundingClientRect: () => element.getBoundingClientRect() }
}
function anchorForRange(range) {
  return { getBoundingClientRect: () => range.getBoundingClientRect() }
}

function clearSelection() {
  selectedPiece.value = null
  selectedBlockRef.value = null
  gestureOpen.value = false
  anchor.value = null
}

function selectBlock(payload) {
  if (state.streaming) return
  if (!payload?.ref || !payload.element) {
    clearSelection()
    return
  }
  const heading = payload.element.querySelector('h2, h3')?.textContent?.trim()
  const label = heading || payload.text.replace(/\s+/g, ' ').slice(0, 48) || payload.ref
  const piece = {
    kind: 'block',
    ref: payload.ref,
    text: payload.text,
    label,
    icon: 'layers',
  }
  selectedPiece.value = piece
  selectedBlockRef.value = payload.ref
  anchor.value = anchorForElement(payload.element)
  gestureOpen.value = true
}

function selectRelated({ item, element }) {
  if (state.streaming) return
  selectedPiece.value = {
    kind: 'related',
    ref: item.title,
    text: item.title,
    label: item.title,
    icon: item.icon || 'lightbulb',
  }
  selectedBlockRef.value = null
  anchor.value = anchorForElement(element)
  gestureOpen.value = true
}

function selectSpan({ text, range }) {
  if (state.streaming) return
  const clean = String(text || '').trim()
  if (!clean) return
  selectedPiece.value = {
    kind: 'span',
    ref: clean.slice(0, 240),
    text: clean.slice(0, 1600),
    label: clean.replace(/\s+/g, ' ').slice(0, 42),
    icon: 'pencil',
  }
  selectedBlockRef.value = null
  anchor.value = anchorForRange(range)
  gestureOpen.value = true
}

function stripPiece(piece) {
  if (!piece) return undefined
  return { kind: piece.kind, ref: piece.ref, text: piece.text }
}

async function onGesture({ gesture, compare_with }) {
  if (state.streaming) return
  const piece = selectedPiece.value
  if (gesture === 'known') {
    clearSelection()
    await store.toggleKnown()
    return
  }
  if (!piece) return
  if (gesture === 'compare') {
    if (!compare_with) return
    clearSelection()
    await store.compareWith(compare_with, stripPiece(piece))
    return
  }
  clearSelection()
  await store.step({ gesture, piece: stripPiece(piece) })
}

async function onComposerSend(text) {
  if (state.streaming || !text.trim()) return
  const piece = selectedPiece.value
  composerText.value = ''
  clearSelection()
  await store.step({
    gesture: 'asked',
    text: text.trim(),
    ...(piece ? { piece: stripPiece(piece) } : {}),
  })
}

async function onAskAnswer(option) {
  if (state.streaming) return
  clearSelection()
  await store.answerAsk(option)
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
  if (state.streaming) return
  store.back()
}
function goForward() {
  if (state.streaming) return
  store.forward()
}

function openFromMap(id) {
  store.openView(id)
}
function seekTrail(index) {
  const id = trailIds.value[index]
  if (id) openFromMap(id)
}
function openGhost(ghost) {
  if (state.streaming) return
  store.openGhost(ghost)
}
function compareFromMap(a, b) {
  if (state.streaming) return
  store.step({ gesture: 'compare', from_view_id: a, compare_with: b })
}

// Wheel out at the top, trackpad pinch or a two-finger pinch opens the map; Escape toggles the
// map and closes the gesture bar first.
let wheelAccum = 0
let pinchStart = 0
let pinchFired = false

function onWheel(event) {
  if (!state.session || state.mapOpen || state.streaming || setupOpen.value) return
  if (event.ctrlKey) {
    if (event.deltaY > 0) {
      event.preventDefault()
      openMap()
    }
    return
  }
  const top = (window.scrollY || document.documentElement.scrollTop || 0) <= 2
  if (top && event.deltaY < -18) {
    wheelAccum += -event.deltaY
    if (wheelAccum > 70) {
      wheelAccum = 0
      event.preventDefault()
      openMap()
    }
  } else {
    wheelAccum = 0
  }
}

const touchDistance = (touches) =>
  Math.hypot(touches[0].clientX - touches[1].clientX, touches[0].clientY - touches[1].clientY)

function onTouchStart(event) {
  if (event.touches.length === 2) {
    pinchStart = touchDistance(event.touches)
    pinchFired = false
  }
}
function onTouchMove(event) {
  if (!pinchStart || event.touches.length !== 2) return
  if (!state.session || state.mapOpen || setupOpen.value) return
  const ratio = touchDistance(event.touches) / pinchStart
  if (ratio < 0.78 && !pinchFired) {
    pinchFired = true
    openMap()
  }
}
function onTouchEnd() {
  if (pinchStart) pinchStart = 0
}

function onKeydown(event) {
  if (event.key === 'Escape') {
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
    if (gestureOpen.value) {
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
    target.closest('.explore-composer, .explore-gesture, [data-explore-piece], .explore-related, [data-selection-owner]')
  ) {
    return
  }
  clearSelection()
}

function onScroll() {
  if (state.mapOpen) wheelAccum = 0
}

onMounted(() => {
  store.loadProfile()
  window.addEventListener('wheel', onWheel, { passive: false })
  window.addEventListener('touchstart', onTouchStart, { passive: true })
  window.addEventListener('touchmove', onTouchMove, { passive: true })
  window.addEventListener('touchend', onTouchEnd, { passive: true })
  window.addEventListener('touchcancel', onTouchEnd, { passive: true })
  window.addEventListener('keydown', onKeydown)
  window.addEventListener('pointerdown', onPointerDown, { capture: true })
  window.addEventListener('scroll', onScroll, { passive: true })
})

onBeforeUnmount(() => {
  prefetchScheduler.cancel()
  window.removeEventListener('wheel', onWheel)
  window.removeEventListener('touchstart', onTouchStart)
  window.removeEventListener('touchmove', onTouchMove)
  window.removeEventListener('touchend', onTouchEnd)
  window.removeEventListener('touchcancel', onTouchEnd)
  window.removeEventListener('keydown', onKeydown)
  window.removeEventListener('pointerdown', onPointerDown, { capture: true })
  window.removeEventListener('scroll', onScroll)
  store.abort()
})

function onGestureOpen(open) {
  gestureOpen.value = open
}
</script>

<template>
  <div ref="scroller" class="explore relative min-h-[calc(100dvh-var(--page-header-height,0px))]">
    <!-- First run: one blank field, no suggestions. -->
    <div
      v-if="showStart"
      class="flex min-h-[calc(100dvh-var(--page-header-height,0px))] items-center px-[6vw]"
    >
      <div class="flex w-full max-w-xl flex-col gap-8 pb-24">
        <h1 class="m-0 text-[clamp(2rem,4.5vw,3.5rem)] leading-[1.05] font-semibold tracking-tight text-fg">
          {{ t('explore.startTitle') }}
        </h1>
        <form
          class="flex items-center gap-2 rounded-full bg-bg-muted py-2 pr-2 pl-5 outline-2 outline-offset-2 outline-transparent transition-[outline-color] focus-within:outline-accent motion-reduce:transition-none"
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
            class="size-10 shrink-0 rounded-full bg-bg-inset text-fg hover:bg-surface-sunk"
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
      <div
        class="sticky top-[var(--page-header-height,0px)] z-30 flex items-center gap-1.5 bg-bg px-3 py-2 sm:px-4"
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
            :disabled="state.streaming"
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
      </div>

      <div v-if="state.loading" class="mx-auto w-full max-w-5xl px-4 pt-8 sm:px-8" aria-busy="true">
        <Skeleton class="mb-6 h-12 w-64" />
        <Skeleton class="mb-4 h-64 w-full rounded-[var(--radius-xl)]" />
        <SkeletonText :lines="4" />
      </div>

      <template v-else>
        <!-- Map: regions, seen views, ghosts, typed edges and the trail. Kept mounted while a view
             is in focus so its viewport is still there when the map is opened again. -->
        <div
          v-if="state.session"
          v-show="state.mapOpen"
          class="relative h-[calc(100dvh-var(--page-header-height,0px)-9.5rem)] min-h-[26rem] w-full"
        >
          <ExploreMap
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
          <Transition name="explore-swap" mode="out-in" :css="motionOn">
          <div :key="view?.id || 'pending'" class="mx-auto w-full max-w-6xl px-4 pt-5 sm:px-8">
            <StatusText v-if="state.error" :text="state.error" error class="mb-4 text-label" />

            <div v-if="!view" class="flex flex-col gap-5" aria-busy="true">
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
                <h1 class="m-0 min-w-0 text-[1.75rem] leading-tight font-semibold tracking-tight text-fg sm:text-[2rem]">
                  {{ view.title }}
                </h1>
              </header>

              <div class="mt-6 grid gap-8 lg:grid-cols-[minmax(0,1fr)_20rem] lg:gap-10">
                <article class="min-w-0">
                  <ExploreSources v-if="store.currentSources.length" :sources="store.currentSources" class="mb-5" />

                  <StatusText
                    v-if="showStatus"
                    :text="state.status"
                    working
                    class="mb-4 text-label"
                  />

                  <div v-if="showSkeleton" class="flex flex-col gap-4" aria-busy="true">
                    <Skeleton class="h-56 w-full rounded-[var(--radius-xl)]" />
                    <SkeletonText :lines="3" />
                    <Skeleton class="h-20 w-full rounded-[var(--radius-xl)]" />
                  </div>

                  <ExploreViewBody
                    v-else-if="source"
                    :key="view.id"
                    :source="source"
                    :streaming="state.streaming"
                    :selected-ref="selectedBlockRef"
                    :known="Boolean(view.known)"
                    :view-id="view.id"
                    :sources="store.currentSources"
                    :ask="store.currentAsk"
                    :disabled="state.streaming"
                    @select-block="selectBlock"
                    @select-span="selectSpan"
                    @answer="onAskAnswer"
                  />
                </article>

                <aside class="min-w-0">
                  <ExploreRelated
                    :related="store.currentRelated"
                    :selected-title="selectedPiece?.kind === 'related' ? selectedPiece.ref : null"
                    :disabled="state.streaming"
                    class="explore-related"
                    @select="selectRelated"
                    @intent="prefetchRelated"
                    @cancel="cancelPrefetch"
                  />
                </aside>
              </div>
            </template>
          </div>
        </Transition>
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

      <ExploreGestureBar
        :open="gestureOpen && !state.mapOpen && Boolean(selectedPiece)"
        :anchor="gestureAnchor"
        :piece="selectedPiece"
        :seen-views="knownViews"
        :current-id="state.viewId"
        :busy="state.streaming"
        @update:open="onGestureOpen"
        @gesture="onGesture"
      />
    </template>

    <ExploreSetup
      :open="setupOpen"
      :prefs="state.prefs"
      :first="setupFirst"
      @save="onSetupSave"
      @skip="onSetupSkip"
    />
  </div>
</template>

<style scoped>
.explore {
  --spatial-map-trail: #efa220;
}
.explore-swap-enter-active,
.explore-swap-leave-active {
  transition:
    opacity 170ms var(--ease-soft, ease-out),
    transform 170ms var(--ease-soft, ease-out);
}
.explore-swap-enter-from {
  opacity: 0;
  transform: translateY(6px);
}
.explore-swap-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}
@media (prefers-reduced-motion: reduce) {
  .explore-swap-enter-active,
  .explore-swap-leave-active {
    transition: none;
  }
}
</style>
