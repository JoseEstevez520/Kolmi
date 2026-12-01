<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { Check, RotateCcw } from '@lucide/vue'
import { useGate } from '../reader.js'
import ExFeedback from '../ExFeedback.vue'
import RCode from '../RCode.vue'
import RText from '../RText.vue'
import Graph from './Graph.vue'
import { facts, run, start } from './engine.js'

// «Change the scope and send requests»: a bean that keeps a name, the controller that uses it, and two
// people who send requests. Pick the scope of the bean and see which object each request uses, what it
// keeps and what it answers. With `goals` it is an exercise: things to make happen, each ticked the
// first time it does. The code, the people, the replies and the goals come from the lesson; the engine
// does what Spring does.
const props = defineProps({
  code: { type: String, required: true }, // the bean; the line `{scope}` is where its scope mark goes
  title: { type: String, default: '' },
  scopes: { type: Array, required: true }, // [{ id, label, mark, color }]
  people: { type: Array, required: true }, // [{ id, name, color }]
  calls: { type: Array, required: true }, // [{ route: 'entrar'|'perfil', text }]; {name} is the person's
  replies: { type: Object, required: true }, // { entrar, perfil }, with {nombre}
  controller: { type: Object, required: true }, // { title, sub: { <scope>: text } }
  object: { type: Object, required: true }, // { title, field, gone }
  start: { type: String, default: 'singleton' },
  goals: { type: Array, default: () => [] }, // [{ text, fact }]: see facts() in engine.js
  labels: { type: Object, required: true }, // every word the lab shows
})
const gate = useGate()
const L = props.labels
const scope = ref(props.start)
const state = ref(start(props.start))
const last = ref(null) // the person whose request ran last

const info = computed(() => props.scopes.find((s) => s.id === scope.value))
const code = computed(() => {
  const lines = props.code.split('\n')
  const at = lines.findIndex((l) => l.includes('{scope}'))
  if (!info.value.mark) return { text: lines.filter((_, i) => i !== at).join('\n'), highlight: '' }
  lines[at] = lines[at].replace('{scope}', info.value.mark)
  return { text: lines.join('\n'), highlight: String(at + 1) }
})

function choose(id) {
  scope.value = id
  state.value = start(id)
  last.value = null
}
function send(person, call) {
  state.value = run(state.value, person, call.route, props.replies)
  last.value = person.id
}
const reset = () => choose(scope.value)

const quote = (v) => (v === null ? 'null' : `"${v}"`)
const nodes = computed(() => {
  const log = state.value.log
  const own = (id) => log.filter((e) => e.who === id).pop()
  const out = []
  for (const p of props.people) {
    out.push({ id: `p:${p.id}`, col: 0, kind: 'request', title: p.name, color: p.color, reply: own(p.id)?.reply, state: last.value === p.id ? 'lit' : undefined })
  }
  out.push({ id: 'ctl', col: 1, kind: 'bean', title: props.controller.title, sub: props.controller.sub[scope.value], color: 'cyan' })
  for (const o of state.value.objects.slice(-4)) {
    out.push({
      id: `o:${o.id}`,
      col: 2,
      kind: 'object',
      title: `${props.object.title} #${o.id}`,
      tag: info.value.label,
      color: info.value.color,
      fields: [{ k: props.object.field, v: quote(o.nombre) }],
      state: o.gone ? 'gone' : undefined,
      goneText: props.object.gone,
    })
  }
  return out
})
const links = computed(() => {
  const log = state.value.log
  const shown = new Set(nodes.value.map((n) => n.id))
  const out = props.people.map((p) => ({ from: `p:${p.id}`, to: 'ctl', color: p.color, dim: last.value !== p.id }))
  for (const p of props.people) {
    const e = log.filter((x) => x.who === p.id).pop()
    if (e && shown.has(`o:${e.obj}`)) out.push({ from: 'ctl', to: `o:${e.obj}`, color: p.color, dim: last.value !== p.id })
  }
  return out
})

const done = reactive(props.goals.map(() => false))
watch(state, (s) => {
  const f = facts(s, props.people, props.replies)
  props.goals.forEach((g, i) => {
    if (!done[i] && f[g.fact]) done[i] = true
  })
  if (props.goals.length) gate?.setCount(done.filter(Boolean).length)
})
const all = computed(() => props.goals.length > 0 && done.every(Boolean))
const fillName = (t, p) => t.replace('{name}', p.name)
</script>

<template>
  <div data-exercise="scope-lab" class="grid gap-3">
    <div class="flex flex-wrap items-center gap-1.5" role="group" :aria-label="L.scope">
      <span class="mr-1 text-label font-medium">{{ L.scope }}</span>
      <button
        v-for="s in scopes"
        :key="s.id"
        type="button"
        class="rt-btn font-mono !px-3 !py-1 !text-label"
        :class="[`rt-${s.color}`, scope === s.id && 'rt-lit rt-tint']"
        :aria-pressed="scope === s.id"
        :data-scope="s.id"
        @click="choose(s.id)"
      >{{ s.label }}</button>
    </div>

    <div class="grid items-start gap-3 md:grid-cols-[minmax(0,0.8fr)_minmax(0,1.3fr)]">
      <RCode :code="code.text" :title="title" :highlight="code.highlight" class="rt-small" />
      <div class="grid min-w-0 gap-2.5">
        <Graph :nodes="nodes" :links="links" :heads="L.heads" />
        <div class="text-meta text-fg-muted" data-created>{{ L.created }} <b class="font-mono text-fg">{{ state.created }}</b></div>
      </div>
    </div>

    <div class="grid gap-1.5" role="group" :aria-label="L.send">
      <div v-for="p in people" :key="p.id" class="flex flex-wrap items-center gap-1.5">
        <span class="w-12 flex-none text-label font-semibold rt-ink" :class="`rt-${p.color}`">{{ p.name }}</span>
        <button v-for="c in calls" :key="c.route" type="button" class="rt-btn font-mono !px-2.5 !py-1 !text-meta" :data-send="`${p.id}:${c.route}`" @click="send(p, c)">{{ fillName(c.text, p) }}</button>
      </div>
      <div>
        <button type="button" class="inline-flex items-center gap-1 rounded-full bg-bg-muted px-2.5 py-0.5 text-meta font-medium hover:bg-bg-inset" data-reset @click="reset"><RotateCcw class="size-3.5" aria-hidden="true" />{{ L.reset }}</button>
      </div>
    </div>

    <template v-if="goals.length">
      <ul class="grid gap-1.5" :aria-label="L.goals">
        <li v-for="(g, i) in goals" :key="i" class="flex items-center gap-2.5 rounded-[14px] px-3.5 py-2 text-label" :class="done[i] ? 'bg-success/15' : 'bg-bg'" :data-goal="i">
          <Check v-if="done[i]" class="size-4 flex-none text-success" aria-hidden="true" />
          <span v-else class="size-4 flex-none rounded-full border border-dashed border-fg-muted" aria-hidden="true" />
          <RText :text="g.text" />
        </li>
      </ul>
      <ExFeedback :kind="all ? 'good' : ''" :text="all ? L.allDone : ''" why="">
        <span v-if="!all" class="inline-flex items-center gap-1 text-label text-fg-muted">{{ L.hint }}</span>
      </ExFeedback>
    </template>
  </div>
</template>
