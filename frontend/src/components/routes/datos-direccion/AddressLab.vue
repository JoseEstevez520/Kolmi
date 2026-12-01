<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { Check, RotateCcw } from '@lucide/vue'
import { useGate } from '../reader.js'
import ExFeedback from '../ExFeedback.vue'
import RBrowser from '../RBrowser.vue'
import RCode from '../RCode.vue'
import RText from '../RText.vue'
import Pieces from './Pieces.vue'
import { handle, pieces as cut } from './engine.js'
import { meets } from './goals.js'

// «Write the address and see what the method gets»: the methods on one side; on the other, an address to
// write (or one to pick), cut into what each part is, the value every parameter receives and the answer.
// With `goals` it is an exercise: things to get, each ticked the first time it is true. The code, the
// routes, the sentences and the goals come from the lesson; the engine does what Spring does.
const props = defineProps({
  code: { type: String, required: true },
  title: { type: String, default: '' },
  routes: { type: Array, required: true }, // see engine.js; each may carry `lines`: the lines of `code` it is
  host: { type: String, default: 'localhost:8080' },
  start: { type: String, default: '' },
  suggest: { type: Array, default: () => [] },
  goals: { type: Array, default: () => [] }, // [{ text, when }]: see goals.js
  labels: { type: Object, required: true }, // every word the lab shows
})
const gate = useGate()
const typed = ref(props.start)
const result = computed(() => handle(props.routes, typed.value))
const parts = computed(() => cut(props.routes, typed.value, result.value))
const route = computed(() => props.routes.find((r) => r.name === result.value.route))
const highlight = computed(() => route.value?.lines || '')
const L = props.labels
const fill = (s, v) => s.replace(/\{(\w+)\}/g, (_, k) => v[k] ?? '')

const shown = (a) => (a.value === null ? 'null' : a.type === 'int' ? String(a.value) : `"${a.value}"`)
const where = (a) => L.source[a.source]
const tone = (a) => ({ path: 'amber', query: 'cyan', default: 'grey', none: 'grey' })[a.source]
const why = computed(() => {
  const w = result.value.why
  if (!w) return ''
  return fill(L.why[w.kind], { param: w.param, key: w.key || w.param, text: w.text ?? '' })
})
const status = computed(() => result.value.status)

const done = reactive(props.goals.map(() => false))
watch(result, (r) => {
  props.goals.forEach((g, i) => {
    if (!done[i] && meets(g.when, r)) done[i] = true
  })
  if (props.goals.length) gate.setCount(done.filter(Boolean).length)
}, { immediate: true })
const all = computed(() => props.goals.length > 0 && done.every(Boolean))
function reset() {
  typed.value = props.start
}
</script>

<template>
  <div data-exercise="address-lab" class="grid gap-3">
    <div class="grid items-start gap-3 md:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)]">
      <RCode :code="code" :title="title" :highlight="highlight" class="rt-small" />

      <div class="grid min-w-0 gap-2.5">
        <!-- the address, written by the person -->
        <RBrowser lit>
          <template #url>
            <span class="flex items-center">
              <span class="flex-none text-fg-muted">{{ host }}</span><input
                v-model="typed"
                type="text"
                spellcheck="false"
                autocomplete="off"
                autocapitalize="off"
                data-address
                :aria-label="L.address"
                class="min-w-0 flex-1 bg-transparent font-mono outline-none"
              >
            </span>
          </template>
          <div class="flex min-h-9 flex-wrap items-center gap-x-1 text-label">
            <span class="mr-1 text-meta text-fg-muted">{{ L.read }}</span>
            <Pieces :pieces="parts" />
          </div>
        </RBrowser>
        <div class="flex flex-wrap items-center gap-1.5" role="group" :aria-label="L.suggest">
          <button v-for="s in suggest" :key="s" type="button" class="rt-btn font-mono !px-2.5 !py-0.5 !text-meta" :data-suggest="s" @click="typed = s">{{ s }}</button>
          <button type="button" class="ml-auto inline-flex items-center gap-1 rounded-full bg-bg-muted px-2.5 py-0.5 text-meta font-medium hover:bg-bg-inset" data-reset @click="reset"><RotateCcw class="size-3.5" aria-hidden="true" />{{ L.reset }}</button>
        </div>

        <!-- what the method receives -->
        <div class="rt-part rt-blue px-4 py-3" data-received>
          <div class="mb-2 text-label font-semibold">{{ L.receives }}</div>
          <div v-if="route && status === 200 && result.args.length" class="grid gap-1.5">
            <div v-for="a in result.args" :key="a.name" class="rt-part flex flex-wrap items-baseline gap-x-3 !rounded-lg px-3 py-1.5 font-mono text-label" :class="`rt-${tone(a)}`" :data-arg="a.name">
              <span class="font-semibold">{{ a.name }}</span><span class="rt-ink font-semibold">{{ shown(a) }}</span><span class="ml-auto font-sans text-meta text-fg-secondary">{{ where(a) }}</span>
            </div>
          </div>
          <div v-else-if="route && status === 200" class="text-label text-fg-muted">{{ L.noParams }}</div>
          <div v-else-if="route" class="text-label text-fg-muted">{{ L.notCalled }}</div>
          <div v-else class="text-label text-fg-muted">{{ L.noMethod }}</div>
        </div>

        <!-- the answer -->
        <div :key="`${typed}`" class="rt-part rt-appear px-4 py-3" :class="status === 200 ? 'rt-green' : 'rt-red'" data-answer>
          <div class="flex items-baseline gap-3">
            <b class="font-mono text-xl" data-status>{{ status }}</b>
            <span v-if="status === 200" class="font-mono text-label" data-body>{{ result.body }}</span>
            <span v-else class="text-label"><RText :text="why" /></span>
          </div>
        </div>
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
