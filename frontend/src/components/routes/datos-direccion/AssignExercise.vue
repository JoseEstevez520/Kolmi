<script setup>
import { computed, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Check, ChevronRight, X } from '@lucide/vue'
import { useGate, useSolution } from '../reader.js'
import { assignSolution } from '../solutions.js'
import ExFeedback from '../ExFeedback.vue'
import AddressBar from './AddressBar.vue'
import RCode from '../RCode.vue'
import RText from '../RText.vue'

// «What does each parameter get?»: a method, an address, and for each parameter the value it will
// receive, picked from a few. Rounds, one at a time. Checking marks the parameters that are wrong; each
// can say why, and none gives its answer. The gate counts the rounds solved.
const props = defineProps({
  // [{ ask, code, file?, address, params: [{ label, choices: [text], answer, why }] }]
  rounds: { type: Array, required: true },
  host: { type: String, default: 'localhost:8080' },
  labels: { type: Object, required: true }, // { receives, next }
})
const { t } = useI18n()
const gate = useGate()
const at = ref(0)
const round = computed(() => props.rounds[at.value])
useSolution(() => assignSolution(round.value))
const picked = reactive({}) // param index -> choice
const state = reactive({}) // param index -> 'good' | 'bad'
const checked = ref(false)
const solved = computed(() => checked.value && round.value.params.every((_, i) => state[i] === 'good'))
const first = computed(() => round.value.params.findIndex((_, i) => state[i] === 'bad'))
const ready = computed(() => round.value.params.every((_, i) => picked[i] !== undefined))

function pick(i, c) {
  if (state[i] === 'good') return
  picked[i] = c
  state[i] = ''
}
function check() {
  checked.value = true
  round.value.params.forEach((p, i) => {
    if (state[i] !== 'good') state[i] = picked[i] === p.answer ? 'good' : 'bad'
  })
  if (!solved.value) gate.wrong()
  else gate.setCount(at.value + 1)
}
function next() {
  at.value += 1
  checked.value = false
  for (const k of Object.keys(picked)) delete picked[k]
  for (const k of Object.keys(state)) delete state[k]
}
</script>

<template>
  <div data-exercise="assign">
    <div v-if="rounds.length > 1" class="mb-2 flex items-center gap-1.5" aria-hidden="true">
      <span v-for="(_, n) in rounds" :key="n" class="h-1.5 rounded-full transition-all duration-300" :class="n < at || (n === at && solved) ? 'w-6 bg-success' : n === at ? 'w-6 bg-fg' : 'w-3 bg-bg-inset'" />
    </div>
    <div :key="at" class="rt-appear">
      <p class="!mb-3 !font-medium !text-fg"><RText :text="round.ask" /></p>
      <RCode :code="round.code" :title="round.file" class="rt-small mb-3 !bg-bg" />
      <AddressBar :host="host" :text="round.address" class="mb-3" />
      <div class="grid gap-2">
        <div v-for="(p, i) in round.params" :key="i" class="rounded-[14px] bg-bg px-3.5 py-2.5" :class="state[i] === 'bad' && 'rt-shake'">
          <div class="mb-1.5 flex items-center gap-2 text-label">
            <span class="font-medium"><RText :text="p.label" /></span>
            <Check v-if="state[i] === 'good'" class="ml-auto size-4 text-success" aria-label="Bien" />
            <X v-else-if="state[i] === 'bad'" class="ml-auto size-4 text-danger" aria-label="Mal" />
          </div>
          <div class="flex flex-wrap gap-1.5" role="group" :aria-label="p.label">
            <button
              v-for="c in p.choices"
              :key="c"
              type="button"
              class="rt-btn font-mono !px-3 !py-1 !text-label"
              :class="picked[i] === c && (state[i] === 'good' ? '!bg-success/15' : state[i] === 'bad' ? '!bg-danger/10' : '!bg-fg !text-bg')"
              :disabled="state[i] === 'good' && picked[i] !== c"
              :aria-pressed="picked[i] === c"
              :data-choice="c"
              @click="pick(i, c)"
            >{{ c }}</button>
          </div>
        </div>
      </div>
      <ExFeedback class="mt-3" :kind="solved ? 'good' : first >= 0 ? 'bad' : ''" :text="solved ? t('routes.reader.right') : t('routes.reader.notThat')" :why="first >= 0 ? round.params[first].why : ''">
        <button v-if="!solved" type="button" data-check class="rt-btn rt-btn-solid" :disabled="!ready" @click="check">{{ t('routes.reader.check') }}</button>
        <button v-else-if="at < rounds.length - 1" type="button" data-next-round class="rt-btn rt-btn-solid ml-auto" @click="next">{{ labels.next }}<ChevronRight class="size-4" aria-hidden="true" /></button>
      </ExFeedback>
    </div>
  </div>
</template>
