<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { Check, Plus, RotateCcw, Table2, X } from '@lucide/vue'
import { useGate } from '../../../components/routes/reader.js'
import ExFeedback from '../../../components/routes/ExFeedback.vue'
import RCode from '../../../components/routes/RCode.vue'
import RText from '../../../components/routes/RText.vue'
import MiniPage from './MiniPage.vue'
import { html, render, sourceLines } from './engine.js'

// «Change the Model and see the page»: the data of the Model on one side, the template on the
// other and the page that comes out, live. Each datum is changed with buttons (no typing), and can
// be taken out of the Model altogether to see what a missing one does. With `goals`, it is an
// exercise: a list of things to get on the page, each ticked the first time it is true.
const props = defineProps({
  nodes: { type: Array, required: true },
  model: { type: Object, required: true }, // where it starts; the type of each value says what its control is
  pool: { type: Object, default: () => ({}) }, // { name: [values it can take] }; for a list, the elements it can hold
  fragments: { type: Object, default: () => ({}) },
  goals: { type: Array, default: () => [] }, // [{ text, met(els) }]
  title: { type: String, default: 'oferta.html' },
})
const gate = useGate()

const DEFAULT_POOL = {
  producto: ['Teclado', 'Ratón', 'Pantalla'],
  precio: [25, 49, 120],
  parecidos: ['Ratón', 'Pantalla', 'Auriculares', 'Teclado'],
}
const options = (k) => props.pool[k] ?? DEFAULT_POOL[k] ?? []
const kind = (v) => (typeof v === 'boolean' ? 'bool' : Array.isArray(v) ? 'list' : 'one')

const values = reactive({ ...props.model })
const removed = reactive(new Set())
const last = ref('')
const view = ref('page') // page | html

const current = computed(() => Object.fromEntries(Object.entries(values).filter(([k]) => !removed.has(k))))
const els = computed(() => render(props.nodes, current.value, props.fragments))
const lines = computed(() => sourceLines(props.nodes))
// The template lines that read the datum that was changed last.
const highlight = computed(() => {
  if (!last.value) return ''
  const k = last.value
  return lines.value.flatMap((l, i) => (l.includes(`\${${k}}`) ? [i + 1] : [])).join(',')
})

function set(k, v) {
  values[k] = v
  last.value = k
}
function toggleIn(k, item) {
  const has = values[k].includes(item)
  const all = options(k)
  values[k] = all.filter((x) => (x === item ? !has : values[k].includes(x)))
  last.value = k
}
function drop(k) {
  removed.add(k)
  last.value = k
}
function put(k) {
  removed.delete(k)
  last.value = k
}
function reset() {
  Object.assign(values, props.model)
  removed.clear()
  last.value = ''
}

// Goals are ticked the first time they are true, and stay ticked.
const done = reactive(props.goals.map(() => false))
watch(els, (page) => {
  props.goals.forEach((g, i) => {
    if (!done[i] && g.met(page)) done[i] = true
  })
  if (props.goals.length) gate.setCount(done.filter(Boolean).length)
}, { immediate: true })
const all = computed(() => props.goals.length > 0 && done.every(Boolean))
</script>

<template>
  <div data-exercise="template-lab" class="grid gap-3">
    <div class="grid items-start gap-3 md:grid-cols-2">
      <!-- the Model, one control per datum -->
      <div class="grid min-w-0 gap-3">
        <div class="rt-part rt-cyan px-3 py-2.5 text-left">
          <div class="mb-2 flex items-center gap-2 text-label font-semibold">
            <Table2 class="size-4 rt-ink" aria-hidden="true" />Model
            <button type="button" class="ml-auto inline-flex items-center gap-1 rounded-full bg-bg px-2.5 py-0.5 text-meta font-medium hover:bg-bg-inset" data-reset @click="reset"><RotateCcw class="size-3.5" aria-hidden="true" />Empezar de nuevo</button>
          </div>
          <div class="grid gap-1.5">
            <div v-for="(v, k) in model" :key="k" class="rt-part rt-cyan !rounded-lg px-2 py-1.5" :class="[last === k && 'rt-lit', removed.has(k) && 'opacity-60']" :data-datum="k">
              <div class="flex items-center gap-2">
                <span class="font-mono text-meta font-semibold">{{ k }}</span>
                <button v-if="!removed.has(k)" type="button" class="ml-auto grid size-6 place-items-center rounded-full text-fg-muted hover:bg-bg hover:text-fg" :aria-label="`Quitar ${k} del Model`" :title="`Quitar ${k} del Model`" :data-drop="k" @click="drop(k)"><X class="size-4" aria-hidden="true" /></button>
              </div>
              <div v-if="removed.has(k)" class="mt-1 flex items-center gap-2 text-meta italic text-fg-muted">
                No está en el Model
                <button type="button" class="not-italic inline-flex items-center gap-1 rounded-full bg-bg px-2 py-0.5 font-medium text-fg hover:bg-bg-inset" :data-put="k" @click="put(k)"><Plus class="size-3.5" aria-hidden="true" />Ponerlo</button>
              </div>
              <div v-else class="mt-1 flex flex-wrap gap-1">
                <template v-if="kind(model[k]) === 'bool'">
                  <button v-for="b in [true, false]" :key="String(b)" type="button" class="rt-btn !px-2.5 !py-0.5 font-mono !text-meta" :class="values[k] === b && '!bg-fg !text-bg'" :aria-pressed="values[k] === b" :data-value="String(b)" @click="set(k, b)">{{ b }}</button>
                </template>
                <template v-else-if="kind(model[k]) === 'list'">
                  <button v-for="o in options(k)" :key="o" type="button" class="rt-btn !px-2.5 !py-0.5 font-mono !text-meta" :class="values[k].includes(o) && '!bg-fg !text-bg'" :aria-pressed="values[k].includes(o)" :data-value="o" @click="toggleIn(k, o)">{{ o }}</button>
                  <span v-if="!values[k].length" class="self-center text-meta italic text-fg-muted">lista vacía</span>
                </template>
                <template v-else>
                  <button v-for="o in options(k)" :key="o" type="button" class="rt-btn !px-2.5 !py-0.5 font-mono !text-meta" :class="values[k] === o && '!bg-fg !text-bg'" :aria-pressed="values[k] === o" :data-value="String(o)" @click="set(k, o)">{{ o }}</button>
                </template>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- the page that comes out -->
      <div class="grid min-w-0 gap-2">
        <div class="flex justify-center gap-1.5" role="group" aria-label="Qué ver">
          <button type="button" class="rt-btn !px-3 !py-1" :class="view === 'page' && 'rt-btn-solid'" :aria-pressed="view === 'page'" @click="view = 'page'">La página</button>
          <button type="button" class="rt-btn !px-3 !py-1" :class="view === 'html' && 'rt-btn-solid'" :aria-pressed="view === 'html'" data-view-html @click="view = 'html'">El HTML que recibe</button>
        </div>
        <MiniPage v-if="view === 'page'" :els="els" min-h="11rem" lit />
        <div v-else>
          <RCode :code="html(els) || ' '" lang="thymeleaf" title="Lo que llega al navegador" class="rt-small" />
          <p class="!mb-0 mt-1.5 text-center text-meta text-fg-muted">Ya no queda ninguna marca <code class="rt-code">th:</code></p>
        </div>
        <template v-if="goals.length">
          <ul class="grid gap-1.5" aria-label="Lo que falta por conseguir">
            <li v-for="(g, i) in goals" :key="i" class="flex items-center gap-2.5 rounded-[14px] px-3.5 py-2 text-label" :class="done[i] ? 'bg-success/15' : 'bg-bg'" :data-goal="i">
              <Check v-if="done[i]" class="size-4 flex-none text-success" aria-hidden="true" />
              <span v-else class="size-4 flex-none rounded-full border border-dashed border-fg-muted" aria-hidden="true" />
              <RText :text="g.text" />
            </li>
          </ul>
          <ExFeedback :kind="all ? 'good' : ''" :text="all ? 'Las has conseguido todas.' : ''" why="">
            <span v-if="!all" class="inline-flex items-center gap-1 text-label text-fg-muted">Cambia el Model hasta conseguir cada una. Se quedan marcadas.</span>
          </ExFeedback>
        </template>
      </div>
    </div>

    <RCode :code="lines.join('\n')" lang="thymeleaf" :title="title" :highlight="highlight" class="rt-small" />

  </div>
</template>
