<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Check, RotateCcw, Undo2, X } from '@lucide/vue'
import { shuffle, useGate } from './reader.js'
import { wrongSlots } from './checks.js'
import ExFeedback from './ExFeedback.vue'
import RText from './RText.vue'

// Put the steps in order: they are given in the right order and shown shuffled. Tap a step to
// put it in the next free slot, tap a placed one to take it back. When all are in, a wrong one is
// marked and sent back by «Try again»; the ones that are right stay.
const props = defineProps({
  steps: { type: Array, required: true }, // [{ text, why, icon, color }] in the right order
  explanation: { type: String, default: '' },
})
const { t } = useI18n()
const gate = useGate()
const order = shuffle(props.steps.map((_, i) => i)) // how the pool is laid out
const slots = ref(props.steps.map(() => null)) // the step in each slot
const locked = ref(new Set()) // slots that were right in a check
const wrong = ref([])
const result = ref(null) // 'good' | 'bad'
const full = computed(() => slots.value.every((s) => s !== null))
const placed = (i) => slots.value.includes(i)

function pick(i) {
  if (placed(i) || full.value) return
  const k = slots.value.indexOf(null)
  slots.value = slots.value.map((s, n) => (n === k ? i : s))
  result.value = null
  wrong.value = []
  if (full.value) check()
}
function take(k) {
  if (result.value === 'good' || locked.value.has(k) || slots.value[k] === null) return
  slots.value = slots.value.map((s, n) => (n === k ? null : s))
  result.value = null
  wrong.value = []
}
function undo() {
  const last = slots.value.findLastIndex((s, k) => s !== null && !locked.value.has(k))
  if (last >= 0) take(last)
}
function check() {
  wrong.value = wrongSlots(slots.value)
  if (!wrong.value.length) {
    result.value = 'good'
    return gate.setCount(gate.total)
  }
  result.value = 'bad'
  gate.wrong()
}
// Keep what is right, send the rest back to the pool.
function retry() {
  locked.value = new Set(slots.value.map((s, k) => (s === k ? k : -1)).filter((k) => k >= 0))
  slots.value = slots.value.map((s, k) => (locked.value.has(k) ? s : null))
  wrong.value = []
  result.value = null
}
function reset() {
  slots.value = props.steps.map(() => null)
  locked.value = new Set()
  wrong.value = []
  result.value = null
}
const text = computed(() =>
  result.value === 'good' ? t('routes.reader.goodOrder') : wrong.value.length > 1 ? t('routes.reader.stepsWrong', { n: wrong.value.length }) : t('routes.reader.stepWrong', { n: (wrong.value[0] ?? 0) + 1 }),
)
const why = computed(() => (result.value === 'good' ? props.explanation : props.steps[wrong.value[0]]?.why))
</script>

<template>
  <div data-exercise="order">
    <ol class="grid gap-2">
      <li v-for="(_, k) in steps" :key="k">
        <button
          type="button"
          class="rt-choice flex min-h-11 w-full items-center gap-3 rounded-[14px] px-3 py-1.5 text-left"
          :class="[
            slots[k] !== null ? `rt-${steps[slots[k]].color} rt-tint` : 'border-2 border-dashed border-bg-inset text-fg-muted',
            wrong.includes(k) && 'ring-2 ring-danger',
          ]"
          :disabled="slots[k] === null || result === 'good' || locked.has(k)"
          :aria-label="slots[k] === null ? `${k + 1}: —` : undefined"
          @click="take(k)"
        >
          <span class="grid size-6 flex-none place-items-center rounded-full bg-bg font-mono text-meta">{{ k + 1 }}</span>
          <template v-if="slots[k] !== null">
            <span class="rt-ink"><component :is="steps[slots[k]].icon" class="size-4" aria-hidden="true" /></span>
            <span class="flex-1"><RText :text="steps[slots[k]].text" /></span>
            <X v-if="wrong.includes(k)" class="size-4 flex-none text-danger" aria-label="No va ahí" />
            <Check v-else-if="result === 'good' || locked.has(k)" class="size-4 flex-none text-success" aria-label="Bien" />
          </template>
          <span v-else>—</span>
        </button>
      </li>
    </ol>
    <div v-if="result !== 'good' && !full" class="mt-3 flex min-h-[7.5rem] flex-wrap content-start gap-2" role="group" aria-label="Pasos">
      <button
        v-for="i in order"
        v-show="!placed(i)"
        :key="i"
        type="button"
        data-pool
        :class="`rt-${steps[i].color}`"
        class="rt-choice inline-flex items-center gap-2 rounded-xl bg-bg px-3.5 py-2 text-label hover:bg-bg-inset"
        @click="pick(i)"
      >
        <span class="rt-ink"><component :is="steps[i].icon" class="size-4" aria-hidden="true" /></span><RText :text="steps[i].text" />
      </button>
    </div>
    <ExFeedback class="mt-2" :kind="result" :text="text" :why="why">
      <span class="ml-auto flex gap-2">
        <button v-if="result === 'bad'" type="button" class="rt-btn rt-btn-solid" @click="retry"><RotateCcw class="size-4" aria-hidden="true" />{{ t('routes.reader.tryAgainKeep') }}</button>
        <button v-else-if="result !== 'good' && slots.some((s) => s !== null)" type="button" class="rt-btn" :disabled="slots.every((s, k) => s === null || locked.has(k))" @click="undo"><Undo2 class="size-4" aria-hidden="true" />{{ t('routes.reader.undo') }}</button>
        <button v-if="result !== 'good' && slots.some((s) => s !== null)" type="button" class="rt-btn" @click="reset">{{ t('routes.reader.retry') }}</button>
      </span>
    </ExFeedback>
  </div>
</template>
