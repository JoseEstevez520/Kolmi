<script setup>
import { computed, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Check, ChevronRight, Languages, Play, X } from '@lucide/vue'
import { useGate } from '../../../components/routes/reader.js'
import ExFeedback from '../../../components/routes/ExFeedback.vue'
import RText from '../../../components/routes/RText.vue'
import { SpringLogo } from '../../../components/routes/logos.js'

// «Who reads what»: a class whose marks, and package, you can change. You start the application and
// the two readers answer: the compiler (does it compile?) and Spring (what routes did it note?).
// Then the requests the client needs are tried against what Spring noted. The job is to leave the
// class so that every request answers what it should, and to see which reader stops each mistake.
const props = defineProps({
  // [{ ask, file, main, lines: ['text with {slot}'], slots: { id: { options: [...], start: i } },
  //    pkg?: slotId, cls?: slotId, methods: [{ slot, name, returns }], goals: [{ request, expect }], why }]
  rounds: { type: Array, required: true },
})
const { t } = useI18n()
const gate = useGate()

const KNOWN = ['@GetMapping', '@RestController', '@Override']
const at = ref(0)
const round = computed(() => props.rounds[at.value])
const last = computed(() => at.value === props.rounds.length - 1)
const values = reactive({})
const started = ref(false)
const result = ref(null)
const solved = ref(false)

function load() {
  for (const k of Object.keys(values)) delete values[k]
  for (const [id, s] of Object.entries(round.value.slots)) values[id] = s.start
  started.value = false
  result.value = null
  solved.value = false
}
load()

const picked = (id) => round.value.slots[id].options[values[id]]
const lineOf = (id) => round.value.lines.findIndex((l) => l.includes(`{${id}}`)) + 1
const parts = (line) => line.split(/\{(\w+)\}/).map((text, i) => (i % 2 ? { slot: text } : { text }))
const label = (o) => o || '(sin marca)'
const routesOf = (mark) => [...mark.matchAll(/"([^"]*)"/g)].map((m) => m[1])
const closeTo = (pkg, main) => pkg === main || pkg.startsWith(`${main}.`)

function evaluate() {
  const r = round.value
  const file = r.file
  const marks = [...(r.cls ? [r.cls] : []), ...r.methods.map((m) => m.slot)]
  const errors = []
  for (const id of marks) {
    const mark = picked(id)
    if (!mark) continue
    const name = mark.match(/^@\w+/)?.[0]
    if (!KNOWN.includes(name)) errors.push(`${file}:${lineOf(id)}: error: la marca ${name} no existe`)
    else if (name === '@Override') errors.push(`${file}:${lineOf(id)}: error: no hay ningún método de una interfaz que este cumpla`)
  }
  if (errors.length) return { errors, spring: [], routes: {} }

  const spring = [{ text: `Recorre \`${r.main}\` y los paquetes que cuelgan de él.` }]
  const pkg = r.pkg ? picked(r.pkg) : r.main
  if (!closeTo(pkg, r.main)) {
    spring.push({ text: `\`${r.className}\` está en \`${pkg}\`, que no cuelga de ahí: no la mira.`, bad: true })
    return { errors, spring, routes: {} }
  }
  if (r.cls && picked(r.cls) !== '@RestController') {
    spring.push({ text: `\`${r.className}\` no lleva marca: Spring ni la mira.`, bad: true })
    return { errors, spring, routes: {} }
  }
  const routes = {}
  for (const m of r.methods) {
    const mark = picked(m.slot)
    if (!mark) {
      spring.push({ text: `\`${m.name}()\` no lleva marca: no atiende ninguna ruta.`, bad: true })
      continue
    }
    for (const path of routesOf(mark)) {
      routes[path] = m.returns
      spring.push({ text: `\`${path}\` la atiende \`${m.name}()\`.` })
    }
  }
  return { errors, spring, routes }
}

const rows = computed(() => round.value.goals.map((g) => {
  const answer = result.value && !result.value.errors.length ? result.value.routes[g.request] ?? null : undefined
  return { ...g, answer, ok: answer !== undefined && answer === (g.expect ?? null) }
}))

function change(id, e) {
  values[id] = Number(e.target.value)
  started.value = false
  result.value = null
}
function start() {
  if (solved.value) return
  result.value = evaluate()
  started.value = true
  if (rows.value.every((r) => r.ok)) {
    solved.value = true
    return gate.setCount(at.value + 1)
  }
  gate.wrong()
}
function next() {
  at.value += 1
  load()
}
const shown = (a) => (a === null ? '404' : a === undefined ? '' : `200 · ${a}`)
</script>

<template>
  <div data-exercise="markslab">
    <p class="!mb-1 !font-medium !text-fg"><RText :text="round.ask" /></p>

    <div class="grid items-start gap-3">
      <div class="rounded-[18px] bg-bg p-3">
        <div class="mb-2 text-label font-semibold">{{ round.file }}</div>
        <div class="font-mono text-label leading-loose">
          <div v-for="(line, i) in round.lines" :key="i" class="flex items-baseline gap-3">
            <span class="w-4 flex-none select-none text-right text-fg-muted">{{ i + 1 }}</span>
            <span class="min-w-0 whitespace-pre-wrap">
              <template v-for="(p, k) in parts(line)" :key="k">
                <select
                  v-if="p.slot"
                  :value="values[p.slot]"
                  :data-slot="p.slot"
                  class="rt-gap max-w-full cursor-pointer"
                  :disabled="solved"
                  :aria-label="`Línea ${i + 1}`"
                  @change="change(p.slot, $event)"
                >
                  <option v-for="(o, n) in round.slots[p.slot].options" :key="n" :value="n">{{ label(o) }}</option>
                </select>
                <template v-else>{{ p.text }}</template>
              </template>
            </span>
          </div>
        </div>
        <button type="button" data-start class="rt-btn rt-btn-solid mt-3 inline-flex items-center gap-1.5" :disabled="solved" @click="start">
          <Play class="size-4" aria-hidden="true" />Compilar y arrancar
        </button>
      </div>

      <div class="grid min-w-0 gap-3 md:grid-cols-2">
        <div class="grid content-start gap-3">
        <div class="rounded-[18px] bg-bg p-3">
          <div class="mb-1.5 flex items-center gap-2 text-label font-semibold"><Languages class="size-4" aria-hidden="true" />El compilador</div>
          <p v-if="!started" class="!m-0 text-label text-fg-muted">Todavía no has arrancado.</p>
          <p v-else-if="!result.errors.length" class="!m-0 inline-flex items-center gap-1.5 text-label"><Check class="size-4 text-success" aria-hidden="true" />Sin errores.</p>
          <ul v-else class="m-0 grid list-none gap-1 p-0 font-mono text-meta text-danger" data-errors>
            <li v-for="e in result.errors" :key="e">{{ e }}</li>
          </ul>
        </div>

        <div class="rounded-[18px] bg-bg p-3">
          <div class="mb-1.5 flex items-center gap-2 text-label font-semibold"><SpringLogo class="size-4" aria-hidden="true" />Spring</div>
          <p v-if="!started" class="!m-0 text-label text-fg-muted">Todavía no has arrancado.</p>
          <p v-else-if="result.errors.length" class="!m-0 text-label text-fg-muted">No llega a arrancar: el código no compila.</p>
          <ul v-else class="m-0 grid list-none gap-1 p-0 text-label" data-routes>
            <li v-for="(s, i) in result.spring" :key="i" :class="s.bad ? 'text-fg' : 'text-fg-secondary'"><RText :text="s.text" /></li>
          </ul>
        </div>
        </div>

        <div class="rounded-[18px] bg-bg p-3">
          <div class="mb-1.5 text-label font-semibold">Lo que necesita el cliente</div>
          <ul class="m-0 grid list-none gap-1.5 p-0" data-goals>
            <li v-for="g in rows" :key="g.request" class="flex flex-wrap items-center gap-x-2 font-mono text-label">
              <Check v-if="g.ok" class="size-4 flex-none text-success" aria-hidden="true" />
              <X v-else-if="started" class="size-4 flex-none text-danger" aria-hidden="true" />
              <span v-else class="size-4 flex-none rounded-full border border-dashed border-fg-muted" aria-hidden="true" />
              <span>GET {{ g.request }}</span>
              <ChevronRight class="size-4 flex-none text-fg-muted" aria-hidden="true" />
              <span class="text-fg-secondary">{{ g.expect ? `200 · ${g.expect}` : '404' }}</span>
              <span v-if="started && g.answer !== undefined && !g.ok" class="ml-auto text-danger">sale {{ shown(g.answer) }}</span>
            </li>
          </ul>
        </div>
      </div>
    </div>

    <ExFeedback class="mt-3" :kind="solved ? 'good' : started ? 'bad' : ''" :text="solved ? t('routes.reader.right') : 'Todavía no contesta todo lo que pide el cliente.'" :why="solved ? round.why : ''">
      <span v-if="!solved && !started" class="text-label text-fg-muted">Cambia las marcas y arranca para ver qué dice cada uno.</span>
      <button v-if="solved && !last" type="button" data-next-step class="rt-btn rt-btn-solid ml-auto inline-flex items-center gap-1" @click="next">
        {{ t('routes.reader.nextRound') }}<ChevronRight class="size-4" aria-hidden="true" />
      </button>
    </ExFeedback>
  </div>
</template>
