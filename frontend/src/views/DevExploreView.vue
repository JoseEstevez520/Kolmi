<script setup>
import { onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { SidebarLayout } from 'elastic-ui'
import AppSidebar from '../components/AppSidebar.vue'
import ExploreView from './ExploreView.vue'
import { createExploreStore } from '../lib/explore.js'
import { createFixtureTransport } from '../lib/explore-fixtures.js'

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
  <SidebarLayout>
    <AppSidebar :store="store" />
    <main class="min-w-0 flex-1">
      <ExploreView :store="store" :reader-stream="fakeReader" />
    </main>
  </SidebarLayout>
</template>
