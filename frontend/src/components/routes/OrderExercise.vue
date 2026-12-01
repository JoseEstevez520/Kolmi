<script setup>
import { computed, nextTick, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Check, RotateCcw, Undo2, X } from '@lucide/vue'
import { shuffle, useGate } from './reader.js'
import { wrongSlots } from './checks.js'
import { nudgeTarget, placeStep, takeStep } from './order.js'
import { useDrag } from './drag.js'
import ExFeedback from './ExFeedback.vue'
import RText from './RText.vue'

// Put the steps in order: they are given in the right order and shown shuffled. Drag a step into a
// slot (a placed one can be dragged to another slot, or back to the pool), or tap it to put it in
// the next free slot and tap a placed one to take it back; Up and Down on a placed step move it.
// When all are in, a wrong one is marked and sent back by «Try again»; the ones that are right stay.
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

function changed() {
  result.value = null
  wrong.value = []
  if (full.value) check()
}
function put(step, k) {
  const next = placeStep(slots.value, locked.value, step, k)
  if (next === slots.value) return false
  slots.value = next
  landed.value = k
  changed()
  return true
}
function pick(i) {
  if (drag.swallowClick() || placed(i) || full.value) return
  put(i, slots.value.indexOf(null))
}
function take(k) {
  if (drag.swallowClick() || result.value === 'good') return
  const next = takeStep(slots.value, locked.value, k)
  if (next === slots.value) return
  slots.value = next
  result.value = null
  wrong.value = []
}
// Up and Down on a placed step swap it with its neighbour, and the focus goes along with it.
async function nudge(k, by) {
  const to = nudgeTarget(slots.value, locked.value, k, by)
  if (result.value === 'good' || to < 0 || !put(slots.value[k], to)) return
  await nextTick()
  root.value?.querySelector(`[data-slot="${to}"]`)?.focus()
}
const dragSlot = (k) => result.value !== 'good' && slots.value[k] !== null && !locked.value.has(k)
function dropped(id, target) {
  if (!target || result.value === 'good') return
  const [from, n] = id.split(':')
  const [to, m] = target.split(':')
  const step = from === 'pool' ? Number(n) : slots.value[Number(n)]
  if (to === 'slot') put(step, Number(m))
  else if (from === 'slot') take(Number(n))
}
const drag = useDrag({ onDrop: dropped })
const landed = ref(-1)
const root = ref(null)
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
  <div ref="root" data-exercise="order">
    <ol class="grid gap-2">
      <li v-for="(_, k) in steps" :key="k" :data-drop="`slot:${k}`" class="rt-slot" :class="drag.busy && drag.over(`slot:${k}`) && !locked.has(k) && 'rt-slot-open'">
        <button
          type="button"
          :data-slot="k"
          class="rt-choice flex min-h-11 w-full items-center gap-3 rounded-[14px] px-3 py-1.5 text-left"
          :class="[
            slots[k] !== null ? `rt-${steps[slots[k]].color} rt-tint` : 'border-2 border-dashed border-bg-inset text-fg-muted',
            wrong.includes(k) && 'ring-2 ring-danger',
            dragSlot(k) && 'rt-drag',
            drag.is(`slot:${k}`) && 'rt-lift',
            landed === k && slots[k] !== null && 'rt-land',
          ]"
          :style="drag.style(`slot:${k}`)"
          :data-dragging="drag.is(`slot:${k}`) || undefined"
          :disabled="slots[k] === null || result === 'good' || locked.has(k)"
          :aria-label="slots[k] === null ? `${k + 1}: —` : undefined"
          @pointerdown="dragSlot(k) && drag.begin($event, `slot:${k}`)"
          @animationend="landed = -1"
          @keydown.up.prevent="nudge(k, -1)"
          @keydown.down.prevent="nudge(k, 1)"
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
    <div v-if="result !== 'good' && !full" data-drop="pool" class="mt-3 flex min-h-[7.5rem] flex-wrap content-start gap-2 rounded-2xl transition-colors" :class="drag.busy && drag.over('pool') && 'bg-bg'" role="group" aria-label="Pasos">
      <button
        v-for="i in order"
        v-show="!placed(i)"
        :key="i"
        type="button"
        data-pool
        class="rt-choice rt-drag inline-flex items-center gap-2 rounded-xl bg-bg px-3.5 py-2 text-label hover:bg-bg-inset"
        :class="[`rt-${steps[i].color}`, drag.is(`pool:${i}`) && 'rt-lift']"
        :style="drag.style(`pool:${i}`)"
        :data-dragging="drag.is(`pool:${i}`) || undefined"
        @pointerdown="drag.begin($event, `pool:${i}`)"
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
