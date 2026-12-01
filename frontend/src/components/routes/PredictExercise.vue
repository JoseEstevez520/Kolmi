<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Check, ChevronRight, X } from '@lucide/vue'
import { useGate } from './reader.js'
import RCode from './RCode.vue'
import RText from './RText.vue'
import RTerminal from './RTerminal.vue'
import RWhy from './RWhy.vue'

// Rounds, one at a time: something to look at (a program, a situation) and what will happen.
// A wrong pick is marked and can say why; the right one opens the next round.
const props = defineProps({
  // [{ ask, figure?, figureProps?, code?, lang?, file?, output?, options: [{ text, ok, why }], mono?, grid? }]
  rounds: { type: Array, required: true },
})
const { t } = useI18n()
const gate = useGate()
const at = ref(0)
const picked = ref([])
const last = ref(null)
const round = computed(() => props.rounds[at.value])
const solved = computed(() => picked.value.some((i) => round.value.options[i].ok))

function pick(i) {
  if (solved.value || picked.value.includes(i)) return
  picked.value = [...picked.value, i]
  last.value = i
  if (round.value.options[i].ok) gate.setCount(at.value + 1)
  else gate.wrong()
}
function next() {
  at.value += 1
  picked.value = []
  last.value = null
}
const state = (i) => (!picked.value.includes(i) ? '' : round.value.options[i].ok ? 'good' : 'bad')
</script>

<template>
  <div data-exercise="predict">
    <div :key="at" class="rt-appear">
      <p class="!mb-3 !font-medium !text-fg"><RText :text="round.ask" /></p>
      <!-- A drawing made for the exercise. -->
      <component :is="round.figure" v-if="round.figure" v-bind="round.figureProps" :solved="solved" />
      <RCode v-if="round.code" :code="round.code" :lang="round.lang || 'java'" :title="round.file" class="mb-3 !bg-bg" />
      <!-- What really comes out, once it has been guessed. -->
      <RTerminal v-if="round.output && solved" :lines="round.output" :rows="round.output.length" class="mb-3 !bg-bg" />
      <div class="grid gap-2" :class="round.grid || ''">
        <button
          v-for="(o, i) in round.options"
          :key="i"
          type="button"
          class="flex w-full items-center gap-3 rounded-[14px] px-4 py-2.5 text-left transition-colors focus-visible:outline-2 focus-visible:outline-fg"
          :class="[state(i) === 'good' ? 'bg-success/15' : state(i) === 'bad' ? 'rt-shake bg-danger/10' : 'bg-bg hover:bg-bg-inset', solved && !state(i) && 'opacity-50']"
          :aria-pressed="picked.includes(i)"
          @click="pick(i)"
        >
          <span class="flex-1 whitespace-pre-line" :class="round.mono && 'font-mono text-ui'"><RText :text="o.text" /></span>
          <Check v-if="state(i) === 'good'" class="size-5 flex-none text-success" aria-hidden="true" />
          <X v-else-if="state(i) === 'bad'" class="size-5 flex-none text-danger" aria-hidden="true" />
        </button>
      </div>
    </div>
    <div v-if="last !== null" :key="`${at}-${last}`" class="mt-3 flex flex-wrap items-center gap-x-3 gap-y-2 text-label" :class="solved ? 'text-success' : 'text-danger'" role="status">
      {{ solved ? t('routes.reader.right') : t('routes.reader.notThat') }}
      <RWhy :text="round.options[last].why" />
      <button
        v-if="solved && at < rounds.length - 1"
        type="button"
        data-next-round
        class="ml-auto inline-flex items-center gap-1 rounded-xl bg-fg px-3.5 py-1.5 font-medium text-bg hover:opacity-90 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-fg"
        @click="next"
      >{{ t('routes.reader.nextRound') }}<ChevronRight class="size-4" aria-hidden="true" /></button>
    </div>
  </div>
</template>
