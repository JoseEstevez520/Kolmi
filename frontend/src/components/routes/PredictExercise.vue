<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Check, ChevronRight, X } from '@lucide/vue'
import { useGate } from './reader.js'
import ExFeedback from './ExFeedback.vue'
import RCode from './RCode.vue'
import RText from './RText.vue'
import RTerminal from './RTerminal.vue'

// Rounds, one at a time: something to look at (a program, a situation) and what will happen.
// A wrong pick is marked and can say why; the right one opens the next round. Keys: 1–9 pick an
// option while the focus is inside.
const props = defineProps({
  // [{ ask, figure?, figureProps?, code?, lang?, file?, output?, options: [{ text, ok, why }], mono?, grid? }]
  rounds: { type: Array, required: true },
})
const { t } = useI18n()
const gate = useGate()
const at = ref(0)
const picked = ref([])
const last = ref(null)
const shaking = ref(-1)
const round = computed(() => props.rounds[at.value])
const solved = computed(() => picked.value.some((i) => round.value.options[i].ok))

function pick(i) {
  if (solved.value || picked.value.includes(i) || !round.value.options[i]) return
  picked.value = [...picked.value, i]
  last.value = i
  if (round.value.options[i].ok) return gate.setCount(at.value + 1)
  gate.wrong()
  shaking.value = i
  setTimeout(() => (shaking.value = -1), 320)
}
function next() {
  at.value += 1
  picked.value = []
  last.value = null
}
function onKey(e) {
  if (e.altKey || e.ctrlKey || e.metaKey || e.target.closest?.('input, textarea')) return
  if (/^[1-9]$/.test(e.key)) {
    e.preventDefault()
    pick(Number(e.key) - 1)
  } else if (e.key === 'Enter' && solved.value && at.value < props.rounds.length - 1 && !e.target.closest?.('[data-next-round]')) {
    e.preventDefault()
    next()
  }
}
const state = (i) => (!picked.value.includes(i) ? '' : round.value.options[i].ok ? 'good' : 'bad')
</script>

<template>
  <div data-exercise="predict" @keydown="onKey">
    <div v-if="rounds.length > 1" class="mb-2 flex items-center gap-1.5" aria-hidden="true">
      <span v-for="(_, n) in rounds" :key="n" class="h-1.5 rounded-full transition-all duration-300" :class="n < at || (n === at && solved) ? 'w-6 bg-success' : n === at ? 'w-6 bg-fg' : 'w-3 bg-bg-inset'" />
    </div>
    <div :key="at" class="rt-appear">
      <p class="!mb-3 !font-medium !text-fg"><RText :text="round.ask" /></p>
      <!-- A drawing made for the exercise. -->
      <component :is="round.figure" v-if="round.figure" v-bind="round.figureProps" :solved="solved" />
      <RCode v-if="round.code" :code="round.code" :lang="round.lang || 'java'" :title="round.file" class="mb-3 !bg-bg" />
      <!-- What really comes out, once it has been guessed. -->
      <RTerminal v-if="round.output && solved" :lines="round.output" :rows="round.output.length" class="mb-3 !bg-bg" />
      <div class="grid gap-2" :class="round.grid || ''" role="group" :aria-label="round.ask">
        <button
          v-for="(o, i) in round.options"
          :key="i"
          type="button"
          class="rt-choice flex w-full items-center gap-3 rounded-[14px] px-4 py-2.5 text-left"
          :class="[state(i) === 'good' ? 'bg-success/15' : state(i) === 'bad' ? 'bg-danger/10' : 'bg-bg hover:bg-bg-inset', shaking === i && 'rt-shake', solved && !state(i) && 'opacity-50']"
          :aria-pressed="picked.includes(i)"
          :disabled="solved && !state(i)"
          @click="pick(i)"
        >
          <span class="flex-1 whitespace-pre-line" :class="round.mono && 'font-mono text-ui'"><RText :text="o.text" /></span>
          <Check v-if="state(i) === 'good'" class="size-5 flex-none text-success" aria-label="Correcto" />
          <X v-else-if="state(i) === 'bad'" class="size-5 flex-none text-danger" aria-label="Incorrecto" />
        </button>
      </div>
    </div>
    <ExFeedback v-if="last !== null" :key="`${at}-${last}`" class="mt-3" :kind="solved ? 'good' : 'bad'" :text="solved ? t('routes.reader.right') : t('routes.reader.notThat')" :why="round.options[last].why">
      <button v-if="solved && at < rounds.length - 1" type="button" data-next-round class="rt-btn rt-btn-solid ml-auto" @click="next">{{ t('routes.reader.nextRound') }}<ChevronRight class="size-4" aria-hidden="true" /></button>
    </ExFeedback>
  </div>
</template>
