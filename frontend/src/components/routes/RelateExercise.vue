<script setup>
import { computed, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Check } from '@lucide/vue'
import { shuffle, useGate, useSolution } from './reader.js'
import { relateSolution } from './solutions.js'
import ExFeedback from './ExFeedback.vue'
import RText from './RText.vue'

// Join each word on the left with what it means, on the right. Pick one of each, in either
// order. A right match takes the word's colour on both sides, so what goes with what stays seen.
const props = defineProps({
  pairs: { type: Array, required: true }, // [{ id, term, desc, why?, icon, color }]
})
const { t } = useI18n()
const gate = useGate()
useSolution(() => relateSolution(props))
const right = shuffle(props.pairs)
const left = ref(null) // id of the word picked
const side = ref(null) // id of the description picked
const matched = reactive(new Set())
const shaking = ref(false)
const message = ref('')

const by = (id) => props.pairs.find((p) => p.id === id)
const tint = (p) => ({ background: `color-mix(in oklab, var(--c) 18%, var(--color-bg))` })

function pickLeft(p) {
  if (matched.has(p.id)) return
  left.value = left.value === p.id ? null : p.id
  message.value = ''
  settle()
}
function pickRight(p) {
  if (matched.has(p.id)) return
  side.value = side.value === p.id ? null : p.id
  message.value = ''
  settle()
}
function settle() {
  if (!left.value || !side.value) return
  if (left.value === side.value) {
    matched.add(left.value)
    gate.setCount(matched.size)
  } else {
    // It says what the word is not, never which description belongs to it.
    const tried = by(left.value)
    message.value = tried.why || `Vuelve a mirar qué es «${tried.term}»: ese texto describe otra cosa.`
    shaking.value = true
    setTimeout(() => (shaking.value = false), 320)
    gate.wrong()
  }
  left.value = side.value = null
}
const done = computed(() => matched.size === props.pairs.length)
</script>

<template>
  <div data-exercise="relate">
    <div class="grid gap-x-4 gap-y-2.5 sm:grid-cols-2">
      <div class="grid content-start gap-2.5">
        <button
          v-for="p in pairs"
          :key="p.id"
          type="button"
          :class="[`rt-${p.color}`, left === p.id && 'ring-2 ring-[var(--c)]', shaking && left === null && !matched.has(p.id) && 'opacity-90']"
          class="rt-choice flex items-center gap-2.5 rounded-[14px] px-3.5 py-2.5 text-left"
          :style="matched.has(p.id) ? tint(p) : left === p.id ? tint(p) : { background: 'var(--color-bg)' }"
          :aria-pressed="left === p.id"
          :disabled="matched.has(p.id)"
          @click="pickLeft(p)"
        >
          <span class="rt-ink"><component :is="p.icon" class="size-5" aria-hidden="true" /></span>
          <span class="flex-1 font-medium"><RText :text="p.term" /></span>
          <Check v-if="matched.has(p.id)" class="size-4 text-success" aria-label="Unido" />
        </button>
      </div>
      <div class="grid content-start gap-2.5">
        <button
          v-for="p in right"
          :key="p.id"
          type="button"
          :class="[matched.has(p.id) ? `rt-${p.color}` : '', side === p.id && 'ring-2 ring-fg', shaking && side === null && 'rt-shake']"
          class="rt-choice rounded-[14px] px-3.5 py-2.5 text-left"
          :style="matched.has(p.id) ? tint(p) : { background: 'var(--color-bg)' }"
          :aria-pressed="side === p.id"
          :disabled="matched.has(p.id)"
          @click="pickRight(p)"
        >
          <RText :text="p.desc" />
        </button>
      </div>
    </div>
    <ExFeedback class="mt-3" :kind="message ? 'bad' : done ? 'good' : ''" :text="message ? t('routes.reader.noMatch') : t('routes.reader.right')" :why="message" />
  </div>
</template>
