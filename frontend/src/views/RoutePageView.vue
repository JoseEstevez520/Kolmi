<script setup>
import { computed, defineAsyncComponent, nextTick, onBeforeUnmount, provide, ref, shallowRef, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { Button, Callout } from 'elastic-ui'
import RProgress from '../components/routes/RProgress.vue'
import { NAV } from '../components/routes/nav.js'
import RProvide from '../components/routes/RProvide.vue'
import { createReader } from '../components/routes/reader.js'
import { clearRouteContext, setRouteContext } from '../lib/routeContext.js'
import { completePage, getPage, getRoute } from '../lib/routes.js'
import { exitZen, zen } from '../lib/zen.js'
import { contentFor } from '../routes-content/index.js'

// The reader of one Route page: one block per screen, with the exercises that close what follows.
// The page itself is a component written by hand (routes-content/); this view holds what they
// share: who is open, the progress bar, the next page and what the assistant is told.
const { t } = useI18n()
const route = useRoute()
const router = useRouter()

const page = ref(null)
const routeData = ref(null)
const reader = shallowRef(null)
const content = shallowRef(null)
const error = ref('')
const current = ref(0)

const routeId = computed(() => Number(route.params.id))
const pageId = computed(() => Number(route.params.pageId))

async function load() {
  error.value = ''
  page.value = null
  reader.value = null
  content.value = null
  current.value = 0
  clearRouteContext()
  try {
    const [p, r] = await Promise.all([getPage(pageId.value), getRoute(routeId.value)])
    page.value = p
    routeData.value = r
    const solved = new Set(p.exercises.filter((e) => e.solved).map((e) => e.exercise_id))
    reader.value = createReader({ pageId: p.id, solved })
    reader.value.completed = p.state === 'done'
    const loader = contentFor(p.key)
    content.value = loader ? defineAsyncComponent(loader) : null
  } catch (e) {
    // A page that is still locked sends you back to the index, which says what it waits for.
    if (e.status === 403) return router.replace({ path: `/routes/${routeId.value}`, query: { locked: '1' } })
    error.value = e.message || t('routes.reader.loadError')
  }
}

// Full screen: the shell folds while the page is open.
zen.value = true
document.documentElement.classList.add('rt-snap')
watch(pageId, load, { immediate: true })
onBeforeUnmount(() => {
  exitZen()
  document.documentElement.classList.remove('rt-snap')
  clearRouteContext()
  window.removeEventListener('scroll', onScroll)
  window.removeEventListener('keydown', onKey)
})

const blocks = computed(() => reader.value?.blocks || [])
const topic = computed(() => routeData.value?.topics.find((tp) => tp.id === page.value?.topic_id))
const pages = computed(() => (routeData.value?.topics || []).flatMap((tp) => tp.pages))
const next = computed(() => pages.value.find((p) => p.id === page.value?.next_page_id) || null)
const nextOpen = computed(() => !!reader.value?.completed || (!!page.value && page.value.next_state !== 'locked'))
provide(NAV, { get routeId() { return routeId.value }, next, nextOpen })

// Which block is on screen: the last one whose top has gone past the upper part of the window.
function onScroll() {
  const line = window.innerHeight * 0.45
  let at = 0
  blocks.value.forEach((b, i) => {
    if (b.el && b.el.getBoundingClientRect().top <= line) at = i
  })
  current.value = at
}
function goTo(i) {
  const el = blocks.value[i]?.el
  if (!el) return
  const reduced = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
  el.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth', block: 'start' })
}
// Arrows move between blocks, but never take the keys from a button, a field or a link.
function onKey(e) {
  if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return
  if (e.target.closest?.('button, a, input, textarea, select, [contenteditable]')) return
  // Escape leaves full screen, unless something else took it (the chat closing).
  if (e.key === 'Escape' && zen.value && !e.defaultPrevented) return exitZen()
  const step = { ArrowRight: 1, ArrowDown: 1, PageDown: 1, ' ': 1, ArrowLeft: -1, ArrowUp: -1, PageUp: -1 }[e.key]
  if (!step) return
  const to = step > 0 ? blocks.value.findIndex((b, i) => i > current.value && b.el) : current.value - 1
  if (to >= 0) {
    e.preventDefault()
    goTo(to)
  }
}
window.addEventListener('scroll', onScroll, { passive: true })
window.addEventListener('keydown', onKey)
watch(() => blocks.value.length, () => nextTick(onScroll))

// What the assistant is told: this block, and the exercise on it, if there is one.
watch(
  () => [reader.value, current.value, blocks.value[current.value]?.done, blocks.value[current.value]?.attempted],
  () => {
    const b = blocks.value[current.value]
    if (!page.value || !b) return
    setRouteContext({
      route_id: routeId.value,
      page_id: page.value.id,
      block_id: b.id,
      exercise: b.gate ? { id: b.gate.id, status: b.done ? 'solved' : b.attempted ? 'attempted' : 'open' } : undefined,
    })
  },
  { immediate: true },
)

// The page is done when every exercise is: a page with none, when its last block is reached.
// The server repeats nothing if it is told twice.
watch(
  () => [reader.value?.gatesDone, current.value, blocks.value.length],
  async ([gatesDone]) => {
    const r = reader.value
    if (!r || r.completed || !blocks.value.length) return
    const finished = r.gates.length ? gatesDone : current.value === blocks.value.length - 1
    if (!finished) return
    r.completed = true
    try {
      await completePage(page.value.id)
    } catch {
      r.completed = false
    }
  },
)
</script>

<template>
  <!-- The shell's own space above and below the page would leave the blocks off their snap. -->
  <div class="-mt-4 -mb-24 min-h-dvh">
    <Callout v-if="error" type="caution" :title="t('routes.reader.loadError')" class="mx-auto mt-16 max-w-xl">
      {{ error }}
      <template #actions>
        <Button variant="ghost" size="sm" @click="load">{{ t('routes.retry') }}</Button>
      </template>
    </Callout>
    <template v-else-if="page">
      <RProgress
        :blocks="blocks"
        :current="current"
        :open="(i) => reader.isOpen(i)"
        :back-to="`/routes/${routeId}`"
        :title="topic?.title || page.title"
        @go="goTo"
      />
      <RProvide v-if="content" :key="page.id" :reader="reader"><component :is="content" /></RProvide>
      <section v-else class="flex min-h-[60dvh] items-center justify-center px-5">
        <p class="text-fg-secondary">{{ t('routes.reader.notWritten') }}</p>
      </section>
    </template>
  </div>
</template>
