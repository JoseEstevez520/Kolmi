<script setup>
import { onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { SidebarLayout, SidebarLayoutHeader } from 'elastic-ui'
import AppSidebar from '../components/AppSidebar.vue'
import ExploreView from './ExploreView.vue'
import { createExploreStore } from '../lib/explore.js'
import { createFixtureTransport } from '../lib/explore-fixtures.js'
import { zen } from '../lib/zen.js'

// Development only (/dev/explore): the real Explore screen against a fixture session, with the
// stream simulated and no backend, inside the app's sidebar (with its past sessions). With no
// query it starts on the blank start field; `?screen=focus` preloads the neuroscience fixture
// with its trail and opens a view, `?screen=gesture` does the same, and `?screen=map` opens the
// map over the full trail.
const route = useRoute()
const store = createExploreStore(createFixtureTransport())

async function fakeReader(selection, _context, { signal, onText, onTextDone }) {
  const answer = `**${selection}** is one of the key concepts in this view. It names the part of the picture that connects the cells, the signals and what they do together.`
  await new Promise((resolve) => setTimeout(resolve, 140))
  if (signal?.aborted) return ''
  onText(answer)
  onTextDone?.()
  return answer
}

onMounted(async () => {
  const screen = String(route.query.screen || '')
  if (!screen) return
  await store.loadSession(String(route.query.session || 'fixture-neuro'))
  if (screen === 'focus' || screen === 'gesture') {
    store.openView(String(route.query.view || 'v-neuro'))
  }
  if (screen === 'map') store.showMap()
})
</script>

<template>
  <SidebarLayout :bare="zen">
    <AppSidebar :store="store" />
    <div class="@container min-w-0 flex-1">
      <SidebarLayoutHeader keep-room class="shadow-none">
        <template #end>
          <div id="header-actions" class="header-actions flex items-center gap-2 empty:hidden" />
        </template>
      </SidebarLayoutHeader>
      <div class="pointer-events-none fixed inset-x-0 top-0 z-30 flex h-14 items-center">
        <div id="zen-actions" class="article pointer-events-auto flex justify-end bg-bg empty:hidden" />
      </div>
      <main class="pt-4 pb-24">
        <ExploreView :store="store" :reader-stream="fakeReader" />
      </main>
    </div>
  </SidebarLayout>
</template>

<style scoped>
.header-actions {
  margin-right: max(0px, (100cqw - min(var(--article-width, 46rem), 100cqw - 2.5rem)) / 2 - 3.25rem);
}
</style>
