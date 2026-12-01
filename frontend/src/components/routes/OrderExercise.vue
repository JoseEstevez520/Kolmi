<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { RotateCcw } from '@lucide/vue'
import { shuffle, useGate } from './reader.js'
import RText from './RText.vue'

// Put the steps in order: they are given in the right order and shown shuffled.
const props = defineProps({
  steps: { type: Array, required: true }, // [{ text, why, icon, color }] in the right order
  explanation: { type: String, default: '' },
})
const { t } = useI18n()
const gate = useGate()
const pool = shuffle(props.steps.map((_, i) => i))
const seq = ref([])
const wrong = ref([])
const result = ref(null) // 'good' | 'bad'
const why = ref(false)
const text = computed(() =>
  result.value === 'good'
    ? t('routes.reader.goodOrder')
    : t('routes.reader.stepWrong', { n: (wrong.value[0] ?? 0) + 1 }),
)
const explained = computed(() => (result.value === 'good' ? props.explanation : props.steps[wrong.value[0]]?.why))

function pick(i) {
  if (seq.value.includes(i) || seq.value.length >= props.steps.length || result.value === 'good') return
  result.value = null
  why.value = false
  seq.value = [...seq.value, i]
  if (seq.value.length < props.steps.length) return
  wrong.value = seq.value.map((v, k) => (v === k ? -1 : k)).filter((k) => k >= 0)
  if (wrong.value.length) {
    result.value = 'bad'
    gate.wrong()
  } else {
    result.value = 'good'
    gate.setCount(gate.total)
  }
}
function reset() {
  seq.value = []
  wrong.value = []
  result.value = null
}
</script>

<template>
  <div data-exercise="order">
    <ol class="grid gap-2">
      <li
        v-for="(_, k) in steps"
        :key="k"
        class="flex min-h-11 items-center gap-3 rounded-[14px] px-3 py-1.5"
        :class="[
          seq[k] !== undefined ? `rt-${steps[seq[k]].color} rt-tint` : 'border-2 border-dashed border-bg-inset text-fg-muted',
          wrong.includes(k) ? 'ring-2 ring-danger' : '',
        ]"
      >
        <span class="grid size-6 flex-none place-items-center rounded-full bg-bg font-mono text-meta">{{ k + 1 }}</span>
        <template v-if="seq[k] !== undefined">
          <span class="rt-ink"><component :is="steps[seq[k]].icon" class="size-4" aria-hidden="true" /></span>
          <span><RText :text="steps[seq[k]].text" /></span>
        </template>
        <span v-else>—</span>
      </li>
    </ol>
    <div class="mt-3 flex flex-wrap gap-2">
      <button
        v-for="i in pool"
        :key="i"
        type="button"
        :class="`rt-${steps[i].color}`"
        class="inline-flex items-center gap-2 rounded-xl bg-bg px-3.5 py-2 text-label transition-opacity hover:bg-bg-inset focus-visible:outline-2 focus-visible:outline-fg disabled:opacity-30"
        :disabled="seq.includes(i) || result === 'good'"
        @click="pick(i)"
      >
        <span class="rt-ink"><component :is="steps[i].icon" class="size-4" aria-hidden="true" /></span><RText :text="steps[i].text" />
      </button>
    </div>
    <div v-if="result" class="mt-3 flex flex-wrap items-center gap-2 text-label" :class="result === 'good' ? 'text-success' : 'text-danger'" role="status">
      {{ text }}
      <button v-if="explained" type="button" class="text-fg-secondary underline underline-offset-2 hover:text-fg" @click="why = !why">{{ t('routes.reader.why') }}</button>
      <span v-if="why" class="basis-full text-fg-secondary"><RText :text="explained" /></span>
    </div>
    <button
      v-if="result !== 'good' && seq.length"
      type="button"
      class="mt-3 inline-flex items-center gap-2 rounded-xl bg-bg-inset px-3.5 py-1.5 text-label font-medium hover:bg-surface-sunk"
      @click="reset"
    ><RotateCcw class="size-4" aria-hidden="true" />{{ t('routes.reader.retry') }}</button>
  </div>
</template>
