<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Check, ChevronRight } from '@lucide/vue'
import { shuffle, useGate } from './reader.js'
import RText from './RText.vue'
import RWhy from './RWhy.vue'

// Writing code with blocks: tap the pieces in order to make the line. Some pieces are traps.
const props = defineProps({
  // [{ ask, answer: ['piece', …], alt?: [[…]], extra?: ['trap'], traps?: { trap: why }, why: string }]
  rounds: { type: Array, required: true },
})
const { t } = useI18n()
const gate = useGate()
const at = ref(0)
const round = computed(() => props.rounds[at.value])
const pools = props.rounds.map((r) => shuffle([...r.answer, ...(r.extra || [])].map((text, id) => ({ id, text }))))
const line = ref([])
const result = ref(null) // 'good' | 'bad'
const wrongAt = ref(-1)
const used = computed(() => new Set(line.value.map((p) => p.id)))
const accepted = computed(() => [round.value.answer, ...(round.value.alt || [])])

function add(piece) {
  if (result.value === 'good' || used.value.has(piece.id)) return
  result.value = null
  line.value = [...line.value, piece]
}
function remove(i) {
  if (result.value === 'good') return
  result.value = null
  line.value = line.value.filter((_, k) => k !== i)
}
function check() {
  const made = line.value.map((p) => p.text)
  if (accepted.value.some((a) => a.length === made.length && a.every((x, i) => x === made[i]))) {
    result.value = 'good'
    gate.setCount(at.value + 1)
    return
  }
  const first = made.findIndex((x, i) => x !== round.value.answer[i])
  wrongAt.value = first < 0 ? made.length : first
  result.value = 'bad'
  gate.wrong()
}
const reason = computed(() => {
  const piece = line.value[wrongAt.value]?.text
  return round.value.traps?.[piece] || round.value.why
})
function next() {
  at.value += 1
  line.value = []
  result.value = null
}
</script>

<template>
  <div data-exercise="blocks">
    <p class="!mb-3 !font-medium !text-fg"><RText :text="round.ask" /></p>
    <div
      class="flex min-h-16 flex-wrap items-center gap-1.5 rounded-[14px] bg-bg px-3 py-3 font-mono text-ui"
      :class="result === 'good' ? '!bg-success/15' : ''"
      aria-live="polite"
    >
      <button
        v-for="(p, i) in line"
        :key="p.id"
        type="button"
        class="rt-appear rounded-lg bg-bg-muted px-2.5 py-1 hover:bg-bg-inset focus-visible:outline-2 focus-visible:outline-fg"
        :class="result === 'bad' && i === wrongAt ? 'ring-2 ring-danger' : ''"
        @click="remove(i)"
      >{{ p.text }}</button>
      <span v-if="result !== 'good'" class="h-6 w-2 animate-pulse rounded-sm bg-bg-inset motion-reduce:animate-none" aria-hidden="true" />
    </div>
    <div v-if="result !== 'good'" class="mt-3 flex flex-wrap gap-2">
      <button
        v-for="p in pools[at]"
        :key="`${at}-${p.id}`"
        type="button"
        data-piece
        class="rounded-xl bg-bg px-3 py-1.5 font-mono text-ui transition-opacity hover:bg-bg-inset focus-visible:outline-2 focus-visible:outline-fg disabled:opacity-25"
        :disabled="used.has(p.id)"
        @click="add(p)"
      >{{ p.text }}</button>
    </div>
    <div class="mt-3 flex flex-wrap items-center gap-x-3 gap-y-2 text-label" role="status">
      <button
        v-if="result !== 'good'"
        type="button"
        data-check
        class="rounded-xl bg-fg px-4 py-1.5 font-medium text-bg hover:opacity-90 disabled:bg-bg-inset disabled:text-fg-muted"
        :disabled="!line.length"
        @click="check"
      >{{ t('routes.reader.check') }}</button>
      <span v-if="result === 'bad'" class="text-danger">{{ t('routes.reader.pieceWrong') }}</span>
      <RWhy v-if="result === 'bad'" :text="reason" />
      <template v-if="result === 'good'">
        <span class="inline-flex items-center gap-1.5 text-success"><Check class="size-4" aria-hidden="true" />{{ t('routes.reader.right') }}</span>
        <button
          v-if="at < rounds.length - 1"
          type="button"
          data-next-round
          class="ml-auto inline-flex items-center gap-1 rounded-xl bg-fg px-3.5 py-1.5 font-medium text-bg hover:opacity-90"
          @click="next"
        >{{ t('routes.reader.nextRound') }}<ChevronRight class="size-4" aria-hidden="true" /></button>
      </template>
    </div>
  </div>
</template>
