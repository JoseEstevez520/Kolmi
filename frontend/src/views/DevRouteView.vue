<script setup>
import { onBeforeUnmount as onLeaveCourseLocale } from 'vue'
import { borrowLocale } from '../lib/i18n.js'
import { computed, defineAsyncComponent, markRaw, nextTick, onBeforeUnmount, provide, ref, shallowRef, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { ThemeToggle } from 'elastic-ui'
import RProgress from '../components/routes/RProgress.vue'
import RProvide from '../components/routes/RProvide.vue'
import { createReader } from '../components/routes/reader.js'
import { NAV } from '../components/routes/nav.js'
import { blockOnScreen, scrollToEl, stepKey } from '../components/routes/scroll.js'
import { zen } from '../lib/zen.js'
import RDocument from '../components/routes/RDocument.js'
import { contentFor } from '../routes-content/index.js'

onLeaveCourseLocale(borrowLocale('es'))

// Development only (/dev/route/spring-boot/t1): one lesson by its key, with the bar and the
// scroll of the real reader and no server. `?open=1` opens every gate, to look a page over.
const route = useRoute()
const key = computed(() => `${route.params.course}/${route.params.page}`)
// Lessons written as data come from the folder in COURSE_DIR: `<course>/<t|p><n>.json`.
const files = import.meta.glob('@course/*/*.json', { import: 'default' })
const dataKeys = Object.keys(files)
  .map((f) => f.replace(/^.*\/([^/]+)\/([^/]+)\.json$/, '$1/$2'))
  .filter((k) => !k.endsWith('/course'))
const keys = [
  ...Array.from({ length: 40 }, (_, i) => ['t', 'p'].map((l) => `spring-boot/${l}${i + 1}`)).flat().filter((k) => contentFor(k)),
  ...dataKeys,
]
const dataFile = (k) => Object.keys(files).find((f) => f.endsWith(`/${k}.json`))
const blocksOf = shallowRef(null)

const reader = shallowRef(null)
const content = shallowRef(null)
const current = ref(0)

function load() {
  const next = createReader({ pageId: 0, solved: new Set() })
  next.report = () => {}
  if (route.query.open) next.isOpen = () => true
  reader.value = next
  const loader = contentFor(key.value)
  const file = dataFile(key.value)
  blocksOf.value = null
  content.value = null
  if (loader) content.value = defineAsyncComponent(loader)
  else if (file) files[file]().then((data) => { blocksOf.value = data.blocks; content.value = markRaw(RDocument) })
  current.value = 0
  window.scrollTo(0, 0)
}

provide(NAV, { routeId: 0, next: ref(null), nextOpen: ref(false) })
const blocks = computed(() => reader.value?.blocks || [])
const onScroll = () => (current.value = blockOnScreen(blocks.value))
window.addEventListener('scroll', onScroll, { passive: true })
window.addEventListener('keydown', stepKey)
zen.value = true
document.documentElement.classList.add('rt-snap')
watch(key, () => route.params.page && load(), { immediate: true })
watch(() => blocks.value.length, () => nextTick(onScroll))
onBeforeUnmount(() => {
  window.removeEventListener('scroll', onScroll)
  window.removeEventListener('keydown', stepKey)
  document.documentElement.classList.remove('rt-snap')
  zen.value = false
})
</script>

<template>
  <div v-if="!route.params.page" class="mx-auto max-w-md px-5 py-16">
    <RouterLink v-for="k in keys" :key="k" :to="`/dev/route/${k}`" class="block rounded-xl px-4 py-2 font-mono hover:bg-bg-muted">{{ k }}</RouterLink>
  </div>
  <div v-else class="min-h-dvh">
    <!-- The app header's row, as the reader finds it. -->
    <header class="fixed inset-x-0 top-0 z-30 flex h-14 items-center gap-3 bg-bg px-4">
      <div id="header-actions" class="flex min-w-0 flex-1 justify-center empty:hidden" />
      <div id="zen-actions" class="mx-auto w-full max-w-2xl empty:hidden" />
      <ThemeToggle />
    </header>
    <div class="pt-14">
      <RProgress v-if="reader" :blocks="blocks" :current="current" :open="(i) => reader.isOpen(i)" back-to="/dev/route" :title="key" @go="(i) => scrollToEl(blocks[i]?.el)" />
      <RProvide v-if="content" :key="key" :reader="reader"><component :is="content" v-bind="blocksOf ? { blocks: blocksOf } : {}" /></RProvide>
    </div>
  </div>
</template>
