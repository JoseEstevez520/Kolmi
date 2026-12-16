<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Check, ChevronRight, PackageCheck } from '@lucide/vue'
import { useGate, useSolution } from '../reader.js'
import { containerSolution } from '../solutions.js'
import { tokens } from '../highlight.js'
import ExFeedback from '../ExFeedback.vue'
import RText from '../RText.vue'

// «Be Spring»: some classes and an empty container. You decide what Spring creates next, and, when
// the class asks for something, which bean it is given. Not every class can be created yet (what it
// asks for has to exist) and some are not beans at all. The container fills as you go.
const props = defineProps({
  // [{ ask, why, classes: [{ name, marks: [], impl?, needs: [{ label, type, gets, because, waits }] }] }]
  // `gets` is the bean it receives, `because` says why that one, `waits` why it cannot be created before.
  rounds: { type: Array, required: true },
  // What the exercise says; `{name}`, `{option}`, `{because}` and `{n}` are filled in.
  // { finishFirst, unmarked, wrongGive, container, empty, create, hint }
  texts: { type: Object, required: true },
})
const { t } = useI18n()
const say = (key, vars = {}) => props.texts[key].replace(/\{(\w+)\}/g, (_, k) => vars[k])
const gate = useGate()

const at = ref(0)
const round = computed(() => props.rounds[at.value])
useSolution(() => containerSolution(round.value))
const last = computed(() => at.value === props.rounds.length - 1)
const bean = (name) => name[0].toLowerCase() + name.slice(1)
const container = ref([]) // [{ name, got: [{ label, bean }] }]
const opening = ref(null) // the class that is being created
const given = ref([]) // what each parameter has received so far
const msg = ref({ kind: '', text: '', why: '' })
const shaking = ref('')
const solved = ref(false)

const beans = computed(() => round.value.classes.filter((c) => c.marks.length))
const inside = (name) => container.value.some((b) => b.name === bean(name))
const code = (c) => {
  const head = [...c.marks, `public class ${c.name}${c.impl ? ` implements ${c.impl}` : ''} {`]
  if (!c.needs.length) return [...head.slice(0, -1), `${head.at(-1)} … }`]
  return [...head, `    public ${c.name}(${c.needs.map((n) => n.label).join(', ')}) { … }`, '}']
}

function load() {
  container.value = []
  opening.value = null
  given.value = []
  msg.value = { kind: '', text: '', why: '' }
  solved.value = false
}
load()

function bad(text, id = '') {
  msg.value = { kind: 'bad', text, why: '' }
  shaking.value = id
  setTimeout(() => (shaking.value = ''), 320)
  gate.wrong()
}
function create(c) {
  container.value = [...container.value, { name: bean(c.name), got: c.needs.map((n, i) => ({ label: n.label, bean: given.value[i] })) }]
  opening.value = null
  given.value = []
  msg.value = { kind: '', text: '', why: '' }
  gate.setCount(at.value + (container.value.length === beans.value.length ? 1 : 0))
  if (container.value.length === beans.value.length) {
    solved.value = true
    msg.value = { kind: 'good', text: t('routes.reader.right'), why: round.value.why }
  }
}
function choose(c) {
  if (solved.value || inside(c.name)) return
  if (opening.value) return bad(say('finishFirst', { name: bean(opening.value) }))
  if (!c.marks.length) return bad(say('unmarked', { name: c.name }), c.name)
  const wait = c.needs.find((n) => !inside(n.gets))
  if (wait) return bad(wait.waits, c.name)
  if (!c.needs.length) return create(c)
  opening.value = c.name
  given.value = []
}
function give(c, option) {
  const n = c.needs[given.value.length]
  if (option !== n.gets) return bad(say('wrongGive', { option, because: n.because }))
  given.value = [...given.value, option]
  msg.value = { kind: '', text: '', why: '' }
  if (given.value.length === c.needs.length) create(c)
}
function next() {
  at.value += 1
  load()
}
const active = computed(() => round.value.classes.find((c) => c.name === opening.value))
const parts = (line) => tokens(line, 'java')
</script>

<template>
  <div data-exercise="container">
    <p class="!mb-3 !font-medium !text-fg"><RText :text="round.ask" /></p>

    <div class="grid items-start gap-3">
      <div class="grid gap-2 sm:grid-cols-2">
        <button
          v-for="c in round.classes"
          :key="c.name"
          type="button"
          :data-class="c.name"
          class="h-full min-w-0 rounded-[14px] bg-bg p-3 text-left transition-opacity focus-visible:outline-2 focus-visible:outline-fg"
          :class="[inside(c.name) ? 'opacity-40' : 'hover:bg-bg-muted', shaking === c.name && 'rt-shake bg-danger/15', opening === c.name && 'ring-2 ring-fg']"
          :disabled="solved || inside(c.name)"
          @click="choose(c)"
        >
          <span class="block whitespace-pre-wrap font-mono text-meta leading-snug [overflow-wrap:anywhere]">
            <span v-for="(l, i) in code(c)" :key="i" class="block"><span v-for="(tk, k) in parts(l)" :key="k" :class="tk.kind && `rt-tk-${tk.kind}`">{{ tk.text }}</span></span>
          </span>
        </button>
      </div>

      <div class="grid min-w-0 items-start gap-3 md:grid-cols-2">
        <div class="rounded-[18px] bg-bg p-3">
          <div class="mb-2 flex items-center gap-2 text-label font-semibold"><PackageCheck class="size-4" aria-hidden="true" />{{ texts.container }}</div>
          <ul class="m-0 grid min-h-16 list-none content-start gap-1.5 p-0" data-beans>
            <li v-for="b in container" :key="b.name" class="rt-part rt-green rt-appear px-3 py-1.5">
              <span class="font-mono text-label font-semibold">{{ b.name }}</span>
              <span v-for="g in b.got" :key="g.label" class="ml-2 inline-flex items-center gap-1 text-meta text-fg-secondary"><ChevronRight class="size-3" aria-hidden="true" />recibe <span class="font-mono">{{ g.bean }}</span></span>
            </li>
            <li v-if="!container.length" class="text-label text-fg-muted">{{ texts.empty }}</li>
          </ul>
        </div>

        <div v-if="active" class="rt-appear rounded-[18px] bg-bg p-3" data-wiring>
          <p class="!mb-2 text-label font-medium"><RText :text="say('create', { name: bean(active.name) })" /></p>
          <div v-for="(n, i) in active.needs" :key="n.label" class="mb-2 last:mb-0">
            <p class="!mb-1 font-mono text-meta text-fg-secondary">{{ n.label }}</p>
            <div v-if="i === given.length" class="flex flex-wrap gap-1.5">
              <button v-for="b in container" :key="b.name" type="button" :data-give="b.name" class="rounded-xl bg-bg-muted px-3 py-1 font-mono text-label hover:bg-bg-inset focus-visible:outline-2 focus-visible:outline-fg" @click="give(active, b.name)">{{ b.name }}</button>
            </div>
            <p v-else-if="i < given.length" class="!m-0 inline-flex items-center gap-1.5 font-mono text-label"><Check class="size-4 text-success" aria-hidden="true" />{{ given[i] }}</p>
          </div>
        </div>
      </div>
    </div>

    <ExFeedback class="mt-3" :kind="msg.kind" :text="msg.text" :why="msg.why">
      <span v-if="!msg.kind" class="text-label text-fg-muted">{{ say('hint', { n: beans.length - container.length }) }}</span>
      <button v-if="solved && !last" type="button" data-next-step class="rt-btn rt-btn-solid ml-auto inline-flex items-center gap-1" @click="next">
        {{ t('routes.reader.nextRound') }}<ChevronRight class="size-4" aria-hidden="true" />
      </button>
    </ExFeedback>
  </div>
</template>
