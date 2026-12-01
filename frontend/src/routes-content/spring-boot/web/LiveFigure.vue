<script setup>
import { ref } from 'vue'
import { RefreshCw } from '@lucide/vue'
import RBrowser from '../../../components/routes/RBrowser.vue'

// Ask for /hora and the code runs again: the answer is made at that moment.
const answers = ref([])
function ask() {
  const now = new Date().toLocaleTimeString('es-ES')
  answers.value = [{ n: (answers.value[0]?.n || 0) + 1, now }, ...answers.value].slice(0, 3)
}
</script>

<template>
  <div class="rt-blue mx-auto max-w-md">
    <RBrowser url="localhost:8080/hora">
      <div class="grid h-24 place-items-center text-center">
        <span v-if="answers.length" :key="answers[0].n" class="rt-appear text-2xl font-bold">Son las {{ answers[0].now }}</span>
        <span v-else class="text-fg-muted">—</span>
      </div>
    </RBrowser>
    <button type="button" class="mx-auto mt-3 flex items-center gap-2 rounded-[14px] bg-fg px-5 py-2.5 font-semibold text-bg hover:opacity-90 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-fg" @click="ask">
      <RefreshCw class="size-4" aria-hidden="true" />Pedir <span class="font-mono">/hora</span>
    </button>
    <ol class="mt-3 min-h-[4.5rem] text-center font-mono text-label text-fg-muted" aria-live="polite">
      <li v-for="a in answers" :key="a.n">petición {{ a.n }} → {{ a.now }}</li>
    </ol>
  </div>
</template>
