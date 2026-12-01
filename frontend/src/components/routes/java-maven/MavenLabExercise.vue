<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Check, ChevronRight, FileCode2, Folder, HardDrive, Wrench, X } from '@lucide/vue'
import { useGate } from '../reader.js'
import ExFeedback from '../ExFeedback.vue'
import RText from '../RText.vue'

// «Maven's workshop»: a project, its `target` folder and `~/.m2`, and the orders you can give.
// Each round is a small job; you decide which orders to give and in which order, and the three
// places change as Maven goes through its phases. What is learned is how far an order goes and
// what it leaves behind.
const props = defineProps({
  // [{ ask, from: { classes, jar, m2, fails }, goal: 'jar' | 'm2' | 'fresh', best?, why }]
  rounds: { type: Array, required: true },
  // Every word on the board and in the notes: { project, files: [3 names], tests, testsFail, testsPass,
  // fix, target, classes, old, empty, m2, notYet, orders, phasesLabel, jar, targetEmpty, stopped,
  // fixed, order, used }
  texts: { type: Object, required: true },
})
const { t } = useI18n()
const gate = useGate()

const PHASES = ['compile', 'test', 'package', 'install']
const x = props.texts
const JAR = x.jar

const at = ref(0)
const round = computed(() => props.rounds[at.value])
const last = computed(() => at.value === props.rounds.length - 1)
const target = ref({ classes: false, jar: false, old: false })
const m2 = ref(false)
const fails = ref(false)
const ran = ref([]) // [{ phase, state: 'ok' | 'fail' }] of the last order
const orders = ref(0)
const cleaned = ref(false) // a `clean` has gone by
const solved = ref(false)
const note = ref('')

function load() {
  const f = round.value.from
  target.value = { classes: !!f.classes, jar: !!f.jar, old: !!f.jar }
  m2.value = !!f.m2
  fails.value = !!f.fails
  ran.value = []
  orders.value = 0
  cleaned.value = false
  solved.value = false
  note.value = ''
}
load()

function goalMet() {
  const g = round.value.goal
  if (g === 'jar') return target.value.jar
  if (g === 'm2') return m2.value
  return cleaned.value && target.value.jar && !target.value.old
}

function give(order) {
  if (solved.value) return
  orders.value += 1
  note.value = ''
  if (order === 'clean') {
    target.value = { classes: false, jar: false, old: false }
    cleaned.value = true
    ran.value = []
    note.value = x.targetEmpty
    return
  }
  ran.value = []
  for (const phase of PHASES.slice(0, PHASES.indexOf(order) + 1)) {
    if (phase === 'test' && fails.value) {
      ran.value = [...ran.value, { phase, state: 'fail' }]
      note.value = x.stopped
      gate.wrong()
      return
    }
    ran.value = [...ran.value, { phase, state: 'ok' }]
    if (phase === 'compile') target.value = { ...target.value, classes: true }
    if (phase === 'package') target.value = { ...target.value, jar: true, old: false }
    if (phase === 'install') m2.value = true
  }
  if (goalMet()) finish()
}
function finish() {
  solved.value = true
  gate.setCount(at.value + 1)
}
function fix() {
  fails.value = false
  note.value = x.fixed
}
function next() {
  at.value += 1
  load()
}
const done = computed(() => (round.value.best && orders.value > round.value.best ? `${round.value.why} ${x.used.replace('{n}', orders.value).replace('{best}', round.value.best)}` : round.value.why))
const stopped = computed(() => ran.value.some((r) => r.state === 'fail') && !solved.value)
const state = (phase) => ran.value.find((r) => r.phase === phase)?.state || ''
</script>

<template>
  <div data-exercise="mavenlab">
    <p class="!mb-3 !font-medium !text-fg"><RText :text="round.ask" /></p>

    <div class="grid items-start gap-3 md:grid-cols-3">
      <div class="rounded-[18px] bg-bg p-3">
        <div class="mb-2 flex items-center gap-2 text-label font-semibold"><Folder class="size-4" aria-hidden="true" />{{ x.project }}</div>
        <ul class="m-0 grid list-none gap-1.5 p-0 font-mono text-label">
          <li class="rt-part rt-violet px-3 py-1">{{ x.files[0] }}</li>
          <li class="rt-part rt-amber px-3 py-1">{{ x.files[1] }}</li>
          <li class="rt-part px-3 py-1" :class="fails ? 'rt-pink' : 'rt-green'" data-tests>{{ x.files[2] }}</li>
        </ul>
        <p class="!mb-0 !mt-2 flex items-center gap-1.5 text-label text-fg-secondary">
          <X v-if="fails" class="size-4 text-danger" aria-hidden="true" /><Check v-else class="size-4 text-success" aria-hidden="true" />
          {{ fails ? x.testsFail : x.testsPass }}
        </p>
        <button v-if="fails" type="button" data-fix class="rt-btn mt-2 inline-flex items-center gap-1.5" @click="fix"><Wrench class="size-4" aria-hidden="true" />{{ x.fix }}</button>
      </div>

      <div class="rounded-[18px] bg-bg p-3">
        <div class="mb-2 flex items-center gap-2 text-label font-semibold"><Folder class="size-4" aria-hidden="true" />{{ x.target }}</div>
        <ul class="m-0 grid min-h-[5.5rem] list-none content-start gap-1.5 p-0 font-mono text-label" data-target>
          <li v-if="target.classes" :key="`c${orders}`" class="rt-part rt-blue rt-appear px-3 py-1">{{ x.classes }}</li>
          <li v-if="target.jar" :key="`j${orders}${target.old}`" class="rt-part rt-appear px-3 py-1" :class="target.old ? 'rt-amber' : 'rt-green'">{{ JAR }}</li>
          <li v-if="!target.classes && !target.jar" class="text-fg-muted">{{ x.empty }}</li>
        </ul>
        <p v-if="target.old" class="!mb-0 !mt-2 text-meta text-fg-muted">{{ x.old }}</p>
      </div>

      <div class="rounded-[18px] bg-bg p-3">
        <div class="mb-2 flex items-center gap-2 text-label font-semibold"><HardDrive class="size-4" aria-hidden="true" />{{ x.m2 }}</div>
        <ul class="m-0 grid min-h-[5.5rem] list-none content-start gap-1.5 p-0 font-mono text-label" data-m2>
          <li v-if="m2" class="rt-part rt-cyan rt-appear px-3 py-1">{{ JAR }}</li>
          <li v-else class="text-fg-muted">{{ x.notYet }}</li>
        </ul>
      </div>
    </div>

    <div class="mt-3 flex flex-wrap items-center gap-2">
      <button type="button" data-order="clean" class="rt-btn font-mono" :disabled="solved" @click="give('clean')">mvn clean</button>
      <button v-for="p in PHASES" :key="p" type="button" :data-order="p" class="rt-btn rt-btn-solid font-mono" :disabled="solved" @click="give(p)">mvn {{ p }}</button>
      <span class="ml-auto text-label text-fg-muted">{{ x.orders }} <b class="font-mono text-fg">{{ orders }}</b></span>
    </div>

    <ol class="mb-0 mt-3 flex list-none flex-wrap gap-2 p-0" :aria-label="x.phasesLabel">
      <li
        v-for="p in PHASES"
        :key="p"
        class="rt-part inline-flex items-center gap-1.5 px-3.5 py-1.5 font-mono text-label"
        :class="[state(p) === 'ok' ? 'rt-green' : state(p) === 'fail' ? 'rt-pink' : 'rt-faded']"
      >
        <Check v-if="state(p) === 'ok'" class="size-4" aria-hidden="true" /><X v-else-if="state(p) === 'fail'" class="size-4" aria-hidden="true" />{{ p }}
      </li>
    </ol>

    <ExFeedback class="mt-3" :kind="solved ? 'good' : stopped ? 'bad' : ''" :text="solved ? t('routes.reader.right') : note" :why="solved ? done : x.order">
      <span v-if="!solved && !stopped && note" class="text-label text-fg-secondary" role="status"><RText :text="note" /></span>
      <button v-if="solved && !last" type="button" data-next-step class="rt-btn rt-btn-solid ml-auto inline-flex items-center gap-1" @click="next">
        {{ t('routes.reader.nextRound') }}<ChevronRight class="size-4" aria-hidden="true" />
      </button>
    </ExFeedback>
  </div>
</template>
