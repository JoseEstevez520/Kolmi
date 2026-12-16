<script setup>
import { computed, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Check, X } from '@lucide/vue'
import { useGate, useSolution } from '../reader.js'
import { planSolution } from '../solutions.js'
import ExFeedback from '../ExFeedback.vue'
import RText from '../RText.vue'
import { lookup } from './icons.js'

// «From the statement to the plan»: a statement, its requirements as cards and the classes the
// answer needs as columns. Put each requirement where it goes and the plan fills in: every column
// grows the lines that requirement adds, so what is left at the end is the outline of the app. A
// wrong column is marked on that card and says why; nothing gives the right one away.
const props = defineProps({
  statement: { type: String, default: '' },
  columns: { type: Array, required: true }, // [{ id, title, file, icon, color }]
  items: { type: Array, required: true }, // [{ text, where, adds, why }]
  labels: { type: Object, default: () => ({}) }, // { pick, place, empty }
})
const { t } = useI18n()
const gate = useGate()
useSolution(() => planSolution(props))
const state = reactive(props.items.map(() => ({ ok: false, tried: [] })))
const picked = ref(null)
const shaking = ref('')
const message = ref(null) // { why }

const pending = computed(() => props.items.map((it, i) => ({ it, i })).filter(({ i }) => !state[i].ok))
const placed = (colId) => props.items.filter((it, i) => state[i].ok && it.where === colId)

function pick(i) {
  picked.value = picked.value === i ? null : i
  message.value = null
}
function put(colId) {
  const i = picked.value
  if (i === null || state[i].tried.includes(colId)) return
  if (props.items[i].where === colId) {
    state[i].ok = true
    picked.value = null
    message.value = null
    gate.setCount(state.filter((s) => s.ok).length)
    return
  }
  state[i].tried = [...state[i].tried, colId]
  message.value = { why: props.items[i].why }
  shaking.value = colId
  setTimeout(() => (shaking.value = ''), 320)
  gate.wrong()
}
function onKey(e) {
  const n = Number(e.key)
  if (n >= 1 && n <= props.columns.length && picked.value !== null) put(props.columns[n - 1].id)
}
const triedHere = (colId) => picked.value !== null && state[picked.value].tried.includes(colId)
</script>

<template>
  <div data-exercise="plan" class="grid gap-4" @keydown="onKey">
    <p v-if="statement" class="rt-window !m-0 px-4 py-3 !text-base"><RText :text="statement" /></p>

    <div class="grid gap-2">
      <p v-if="pending.length" class="!m-0 !text-label text-fg-muted">{{ picked === null ? labels.pick : labels.place }}</p>
      <div class="flex flex-wrap gap-2">
        <button
          v-for="{ it, i } in pending"
          :key="i"
          type="button"
          class="rt-choice rounded-[14px] px-3.5 py-2 text-left"
          :class="picked === i ? 'ring-2 ring-fg' : ''"
          :style="{ background: 'var(--color-bg)' }"
          :aria-pressed="picked === i"
          @click="pick(i)"
        ><RText :text="it.text" /></button>
      </div>
    </div>

    <div class="grid gap-3 sm:grid-cols-3">
      <button
        v-for="(c, k) in columns"
        :key="c.id"
        type="button"
        class="rt-part rt-move flex min-h-40 flex-col gap-2 px-3.5 py-3 text-left"
        :class="[`rt-${c.color}`, shaking === c.id && 'rt-shake', picked !== null && !triedHere(c.id) && 'cursor-pointer hover:rt-lit', triedHere(c.id) && 'opacity-50']"
        :disabled="picked === null || triedHere(c.id)"
        :aria-label="`${c.title}, ${c.file}`"
        @click="put(c.id)"
      >
        <span class="flex items-center gap-2 font-semibold">
          <component :is="lookup(c.icon)" class="size-5 rt-ink" aria-hidden="true" />{{ c.title }}
          <X v-if="triedHere(c.id)" class="ml-auto size-4 text-danger" aria-hidden="true" />
          <span v-else-if="picked !== null" class="ml-auto text-meta text-fg-muted">{{ k + 1 }}</span>
        </span>
        <span class="font-mono text-meta text-fg-secondary">{{ c.file }}</span>
        <span class="grid gap-1 font-mono text-label">
          <span v-for="(it, n) in placed(c.id)" :key="n" class="rt-appear flex gap-1.5 rounded-lg bg-bg/70 px-2 py-1"><Check class="mt-0.5 size-3.5 flex-none text-success" aria-hidden="true" /><span class="min-w-0 break-words">{{ it.adds }}</span></span>
          <span v-if="!placed(c.id).length" class="text-fg-muted">{{ labels.empty }}</span>
        </span>
      </button>
    </div>
    <ExFeedback :kind="message ? 'bad' : ''" :text="t('routes.reader.notThat')" :why="message ? message.why : ''" />
  </div>
</template>
