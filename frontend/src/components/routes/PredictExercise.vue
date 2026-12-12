<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { ChevronRight } from '@lucide/vue'
import { Quiz, QuizOption } from 'elastic-ui'
import { useGate } from './reader.js'
import RCode from './RCode.vue'
import RText from './RText.vue'
import RTerminal from './RTerminal.vue'

// Rounds, one at a time: something to look at (a program, a situation) and what will happen, as
// the library's Quiz. A wrong pick is marked with its reason; the right one shows what really
// comes out and opens the next round.
const props = defineProps({
  // [{ ask, figure?, figureProps?, code?, lang?, file?, output?, options: [{ text, ok, why }], mono?, grid? }]
  rounds: { type: Array, required: true },
})
const { t } = useI18n()
const gate = useGate()
const at = ref(0)
const solved = ref(false)
const round = computed(() => props.rounds[at.value])
const last = computed(() => at.value === props.rounds.length - 1)

function onAnswer({ correct, settled }) {
  if (settled) return
  if (!correct) return gate?.wrong()
  solved.value = true
  gate?.setCount(at.value + 1)
}
function next() {
  at.value += 1
  solved.value = false
}
function onKey(e) {
  if (e.key !== 'Enter' || !solved.value || last.value || e.target.closest?.('[data-next-round], [data-quiz-option]')) return
  e.preventDefault()
  next()
}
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
      <Quiz :label="round.ask" :class="round.grid || ''" @answer="onAnswer">
        <QuizOption v-for="(o, i) in round.options" :key="i" :value="String(i)" :correct="!!o.ok" :mono="!!round.mono">
          <RText :text="o.text" />
          <template v-if="o.why" #why><RText :text="o.why" /></template>
        </QuizOption>
      </Quiz>
    </div>
    <div v-if="solved && !last" class="mt-3 flex">
      <button type="button" data-next-round class="rt-btn rt-btn-solid ml-auto" @click="next">{{ t('routes.reader.nextRound') }}<ChevronRight class="size-4" aria-hidden="true" /></button>
    </div>
  </div>
</template>
