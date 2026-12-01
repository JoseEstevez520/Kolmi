<script setup>
import { ref } from 'vue'
import { RefreshCw } from '@lucide/vue'
import RBrowser from '../RBrowser.vue'

// Ask for a route and the code runs again: the answer is made at that moment. What the button, the
// answer and the log say comes as props, with `{time}` and `{n}` where they go.
defineProps({
  url: { type: String, required: true },
  route: { type: String, required: true },
  ask: { type: String, required: true },
  answer: { type: String, required: true },
  log: { type: String, required: true },
})
const answers = ref([])
function request() {
  const now = new Date().toLocaleTimeString('es-ES')
  answers.value = [{ n: (answers.value[0]?.n || 0) + 1, now }, ...answers.value].slice(0, 3)
}
const fill = (tpl, a) => tpl.replace('{time}', a.now).replace('{n}', a.n)
</script>

<template>
  <div class="rt-blue mx-auto mt-5 max-w-md">
    <RBrowser :url="url">
      <div class="grid h-24 place-items-center text-center">
        <span v-if="answers.length" :key="answers[0].n" class="rt-appear text-2xl font-bold">{{ fill(answer, answers[0]) }}</span>
        <span v-else class="text-fg-muted">—</span>
      </div>
    </RBrowser>
    <button type="button" class="mx-auto mt-3 flex items-center gap-2 rounded-[14px] bg-fg px-5 py-2.5 font-semibold text-bg hover:opacity-90 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-fg" @click="request">
      <RefreshCw class="size-4" aria-hidden="true" />{{ ask }} <span class="font-mono">{{ route }}</span>
    </button>
    <ol class="mt-3 min-h-[4.5rem] text-center font-mono text-label text-fg-muted" aria-live="polite">
      <li v-for="a in answers" :key="a.n">{{ fill(log, a) }}</li>
    </ol>
  </div>
</template>
