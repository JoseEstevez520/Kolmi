<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { ChevronRight, FileCode2, FilePlus2 } from '@lucide/vue'
import { useGate, useSolution } from '../reader.js'
import { compileLabSolution } from '../solutions.js'
import { tokens } from '../highlight.js'
import ExFeedback from '../ExFeedback.vue'
import RText from '../RText.vue'
import RTerminal from '../RTerminal.vue'

// «Compile and run»: a program, the folder it lives in and a terminal with the two orders from the
// lesson. Nothing is explained here: you press, and what is in the folder and on the screen tells
// you what each order did. Each round has a goal for the screen; some programs have a line that
// does not compile (tap it to fix it, once you have read the error) or need one more line.
const props = defineProps({
  // [{ ask, name, lines: [{ text, bad?: fixedText }], compiled?: true, add?: { label, line }, goal: ['…'], why }]
  rounds: { type: Array, required: true },
  // Everything the lab says, in the lesson's words; `{name}` and `{n}` go where the program's name and
  // the line number belong. Keys: folder, goal, fix, error, noClass, ok, hasClass, missing,
  // missingNote, stale, lineOk, fixed, edited.
  texts: { type: Object, required: true },
})
const say = (key, vars = {}) => props.texts[key].replace(/\{(\w+)\}/g, (_, k) => vars[k])
const { t } = useI18n()
const gate = useGate()

const at = ref(0)
const src = ref([])
const compiled = ref(null) // what the `.class` would print, or null when there is none
const log = ref([])
const note = ref('') // a short sentence about the last thing tried
const wrong = ref(-1) // a line tapped that was not the broken one
const added = ref(false)
const solved = ref(false)

const round = computed(() => props.rounds[at.value])
useSolution(() => compileLabSolution(round.value))
const last = computed(() => at.value === props.rounds.length - 1)
const hasBad = computed(() => src.value.some((l) => l.bad))
const canFix = computed(() => round.value.lines.some((l) => l.bad) && !solved.value)

function load() {
  src.value = round.value.lines.map((l) => ({ text: l.text, bad: !!l.bad, fixed: l.bad || '' }))
  compiled.value = round.value.compiled ? prints(src.value) : null
  log.value = []
  note.value = ''
  wrong.value = -1
  added.value = false
  solved.value = false
}
// What a program writes: the text of its `println` lines, in order.
const prints = (lines) => lines.map((l) => l.text.match(/System\.out\.println\("(.*)"\);/)?.[1]).filter((s) => s !== undefined)
load()
const name = computed(() => round.value.name)

function compile() {
  if (solved.value) return
  const cmd = { text: `javac ${name.value}.java`, kind: 'cmd' }
  const i = src.value.findIndex((l) => l.bad)
  if (i >= 0) {
    log.value = [...log.value, cmd, { text: say('error', { name: name.value, n: i + 1 }), kind: 'err' }]
    note.value = say('noClass')
    return gate.wrong()
  }
  compiled.value = prints(src.value)
  log.value = [...log.value, cmd, { text: say('ok'), kind: 'ok' }]
  note.value = say('hasClass', { name: name.value })
}
function run() {
  if (solved.value) return
  const cmd = { text: `java ${name.value}`, kind: 'cmd' }
  if (!compiled.value) {
    log.value = [...log.value, cmd, { text: say('missing', { name: name.value }), kind: 'err' }]
    note.value = say('missingNote')
    return gate.wrong()
  }
  log.value = [...log.value, cmd, ...compiled.value.map((text) => ({ text, kind: 'out' }))]
  const goal = round.value.goal
  if (compiled.value.length === goal.length && compiled.value.every((s, k) => s === goal[k])) {
    solved.value = true
    note.value = ''
    return gate.setCount(at.value + 1)
  }
  gate.wrong()
  note.value = compiled.value.length ? say('stale') : ''
}
function tap(i) {
  const l = src.value[i]
  if (!canFix.value) return
  if (!l.bad) {
    wrong.value = i
    note.value = say('lineOk', { n: i + 1 })
    return gate.wrong()
  }
  wrong.value = -1
  src.value = src.value.map((x, k) => (k === i ? { text: l.fixed, bad: false, fixed: '' } : x))
  note.value = say('fixed', { n: i + 1 })
}
function add() {
  if (added.value || solved.value) return
  const a = round.value.add
  src.value = [...src.value.slice(0, -2), { text: a.line, bad: false, fixed: '' }, ...src.value.slice(-2)]
  added.value = true
  note.value = say('edited')
}
function next() {
  at.value += 1
  load()
}
const parts = (text) => tokens(text, 'java')
</script>

<template>
  <div data-exercise="compilelab">
    <p class="!mb-3 !font-medium !text-fg"><RText :text="round.ask" /></p>

    <div class="grid items-start gap-3">
      <div class="grid gap-3">
        <div class="rounded-[18px] bg-bg p-3">
          <div class="mb-2 flex items-center gap-2 text-label font-semibold"><FileCode2 class="size-4" aria-hidden="true" />{{ name }}.java</div>
          <ol class="m-0 list-none p-0 font-mono text-label leading-relaxed">
            <li v-for="(l, i) in src" :key="i" class="flex">
              <button
                type="button"
                :data-line="i + 1"
                class="flex w-full items-baseline gap-3 rounded-lg px-2 py-0.5 text-left focus-visible:outline-2 focus-visible:outline-fg"
                :class="[canFix ? 'hover:bg-bg-muted' : 'cursor-default', wrong === i && 'rt-shake bg-danger/15']"
                :tabindex="canFix ? 0 : -1"
                @click="tap(i)"
              >
                <span class="w-4 flex-none select-none text-right text-fg-muted">{{ i + 1 }}</span>
                <span class="whitespace-pre"><span v-for="(tk, k) in parts(l.text)" :key="k" :class="tk.kind && `rt-tk-${tk.kind}`">{{ tk.text }}</span></span>
              </button>
            </li>
          </ol>
          <button v-if="round.add" type="button" data-add class="rt-btn mt-2 inline-flex items-center gap-1.5" :disabled="added || solved" @click="add">
            <FilePlus2 class="size-4" aria-hidden="true" />{{ round.add.label }}
          </button>
          <p v-if="canFix" class="!mb-0 !mt-2 text-meta text-fg-muted">{{ texts.fix }}</p>
        </div>

        <div class="rounded-[18px] bg-bg p-3">
          <div class="mb-2 text-label font-semibold">{{ texts.folder }}</div>
          <ul class="m-0 flex list-none flex-wrap gap-2 p-0 font-mono text-label">
            <li class="rt-part rt-blue px-3 py-1">{{ name }}.java</li>
            <li v-if="compiled" :key="'class'" class="rt-part rt-green rt-appear px-3 py-1">{{ name }}.class</li>
          </ul>
        </div>
      </div>

      <div class="grid min-w-0 gap-3">
        <div class="flex flex-wrap gap-2">
          <button type="button" data-compile class="rt-btn rt-btn-solid font-mono" :disabled="solved" @click="compile">javac {{ name }}.java</button>
          <button type="button" data-run class="rt-btn rt-btn-solid font-mono" :disabled="solved" @click="run">java {{ name }}</button>
        </div>
        <RTerminal :lines="log.slice(-8)" :rows="5" />
        <div class="rounded-[18px] bg-bg p-3">
          <div class="mb-1.5 text-label font-semibold">{{ texts.goal }}</div>
          <p class="!m-0 font-mono text-label text-fg-secondary">{{ round.goal.join(' · ') }}</p>
        </div>
      </div>
    </div>

    <ExFeedback class="mt-3" :kind="solved ? 'good' : ''" :text="t('routes.reader.right')" :why="round.why">
      <span v-if="!solved && note" class="text-label text-fg-secondary" role="status"><RText :text="note" /></span>
      <button v-if="solved && !last" type="button" data-next-step class="rt-btn rt-btn-solid ml-auto inline-flex items-center gap-1" @click="next">
        {{ t('routes.reader.nextRound') }}<ChevronRight class="size-4" aria-hidden="true" />
      </button>
    </ExFeedback>
  </div>
</template>
