<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Check, ChevronRight } from '@lucide/vue'
import { shuffle, useGate, useSolution } from '../reader.js'
import { designSolution } from '../solutions.js'
import ExFeedback from '../ExFeedback.vue'
import RCode from '../RCode.vue'
import RText from '../RText.vue'

// «Decide what is needed»: a small statement and a set of candidate pieces. You choose the ones the
// statement needs; the program that you have chosen builds up on the right, so you can read what
// you are deciding. A piece that is left over or one that is missing is named, with its reason.
const props = defineProps({
  // [{ ask, statement, wrap?: [open, close], join?, why?, pieces: [{ kind, code, ok, why, miss? }] }]
  rounds: { type: Array, required: true },
})
const { t } = useI18n()
const gate = useGate()

const at = ref(0)
const round = computed(() => props.rounds[at.value])
useSolution(() => designSolution(round.value))
const order = ref([])
const chosen = ref(new Set())
const result = ref(null) // 'good' | 'bad'
const blame = ref(-1) // the piece the feedback talks about
const last = computed(() => at.value === props.rounds.length - 1)

function load() {
  order.value = shuffle(round.value.pieces.map((_, i) => i))
  chosen.value = new Set()
  result.value = null
  blame.value = -1
}
load()

function toggle(i) {
  if (result.value === 'good') return
  const next = new Set(chosen.value)
  if (!next.delete(i)) next.add(i)
  chosen.value = next
  result.value = null
  blame.value = -1
}
function check() {
  const pieces = round.value.pieces
  // A piece that is left over comes first: then the one that is missing.
  const over = pieces.findIndex((p, i) => chosen.value.has(i) && !p.ok)
  const missing = pieces.findIndex((p, i) => !chosen.value.has(i) && p.ok)
  blame.value = over >= 0 ? over : missing
  if (blame.value < 0) {
    result.value = 'good'
    return gate.setCount(at.value + 1)
  }
  result.value = 'bad'
  gate.wrong()
}
function next() {
  at.value += 1
  load()
}

const program = computed(() => {
  const body = round.value.pieces.filter((_, i) => chosen.value.has(i)).map((p) => p.code)
  const sep = round.value.join ?? '\n\n'
  if (!round.value.wrap) return body.join(sep)
  const [open, close] = round.value.wrap
  return [open, body.map((b) => b.split('\n').map((l) => (l ? `    ${l}` : l)).join('\n')).join(sep), close].join('\n')
})
const text = computed(() => {
  if (result.value === 'good') return t('routes.reader.right')
  const p = round.value.pieces[blame.value]
  return p && !p.ok ? 'Esa pieza sobra.' : 'Falta una pieza.'
})
const why = computed(() => {
  if (result.value === 'good') return round.value.why || ''
  const p = round.value.pieces[blame.value]
  return p ? (p.ok ? p.miss || p.why : p.why) : ''
})
const status = (i) => (result.value === 'bad' && blame.value === i ? (round.value.pieces[i].ok ? 'miss' : 'over') : '')
</script>

<template>
  <div data-exercise="design">
    <p class="!mb-1 !font-medium !text-fg"><RText :text="round.ask" /></p>
    <p class="!mb-3 text-fg-secondary"><RText :text="round.statement" /></p>

    <div class="grid gap-3">
      <ul class="m-0 grid list-none items-start gap-1.5 p-0 sm:grid-cols-2" aria-label="Piezas posibles">
        <li v-for="i in order" :key="i" class="min-w-0">
          <button
            type="button"
            :data-piece="i"
            :aria-pressed="chosen.has(i)"
            class="flex w-full items-start gap-3 rounded-[14px] px-3.5 py-2 text-left transition-colors focus-visible:outline-2 focus-visible:outline-fg"
            :class="[
              status(i) === 'over' ? 'rt-shake bg-danger/15' : status(i) === 'miss' ? 'bg-warning/20' : chosen.has(i) ? 'bg-fg/10' : 'bg-bg hover:bg-bg-muted',
              result === 'good' && 'cursor-default',
            ]"
            @click="toggle(i)"
          >
            <span class="mt-0.5 grid size-5 flex-none place-items-center rounded-md" :class="chosen.has(i) ? 'bg-fg text-bg' : 'bg-bg-muted'">
              <Check v-if="chosen.has(i)" class="size-3.5" aria-hidden="true" />
            </span>
            <span class="min-w-0">
              <span class="block text-meta text-fg-muted">{{ round.pieces[i].kind }}</span>
              <span class="block whitespace-pre-wrap font-mono text-meta leading-snug [overflow-wrap:anywhere]">{{ round.pieces[i].code }}</span>
            </span>
          </button>
        </li>
      </ul>

      <div class="min-w-0">
        <p class="!mb-1.5 text-label font-semibold">Lo que llevas</p>
        <RCode v-if="chosen.size" :code="program" class="rt-small !bg-bg" />
        <p v-else class="grid min-h-24 place-items-center rounded-[18px] bg-bg p-3 text-center text-label text-fg-muted">Elige piezas y aquí se ve el programa que montas.</p>
      </div>
    </div>

    <ExFeedback class="mt-3" :kind="result || ''" :text="text" :why="why">
      <button v-if="result !== 'good'" type="button" data-check class="rt-btn rt-btn-solid" :disabled="!chosen.size" @click="check">{{ t('routes.reader.check') }}</button>
      <button v-else-if="!last" type="button" data-next-step class="rt-btn rt-btn-solid ml-auto inline-flex items-center gap-1" @click="next">
        {{ t('routes.reader.nextRound') }}<ChevronRight class="size-4" aria-hidden="true" />
      </button>
    </ExFeedback>
  </div>
</template>
