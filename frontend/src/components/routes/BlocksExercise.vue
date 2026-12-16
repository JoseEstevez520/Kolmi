<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { ChevronRight, Undo2 } from '@lucide/vue'
import { shuffle, useGate, useSolution } from './reader.js'
import { blocksSolution } from './solutions.js'
import { firstMismatch, isAccepted } from './checks.js'
import ExFeedback from './ExFeedback.vue'
import RText from './RText.vue'

// Writing code with blocks: tap the pieces in order to make the line; tap a placed one to take it
// out. Some pieces are traps. Keys: Backspace takes the last one off, Enter checks (with the focus
// on the line).
const props = defineProps({
  // [{ ask, answer: ['piece', …], alt?: [[…]], extra?: ['trap'], traps?: { trap: why }, why: string }]
  rounds: { type: Array, required: true },
})
const { t } = useI18n()
const gate = useGate()
const at = ref(0)
const round = computed(() => props.rounds[at.value])
useSolution(() => blocksSolution(round.value))
const pools = props.rounds.map((r) => shuffle([...r.answer, ...(r.extra || [])].map((text, id) => ({ id, text }))))
const line = ref([])
const result = ref(null) // 'good' | 'bad'
const wrongAt = ref(-1)
const used = computed(() => new Set(line.value.map((p) => p.id)))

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
  if (!line.value.length || result.value === 'good') return
  const made = line.value.map((p) => p.text)
  if (isAccepted(made, [round.value.answer, ...(round.value.alt || [])])) {
    result.value = 'good'
    return gate.setCount(at.value + 1)
  }
  wrongAt.value = firstMismatch(made, round.value.answer)
  result.value = 'bad'
  gate.wrong()
}
function onKey(e) {
  if (e.key === 'Backspace' && line.value.length) {
    e.preventDefault()
    remove(line.value.length - 1)
  } else if (e.key === 'Enter' && e.target.matches?.('[data-line]')) {
    e.preventDefault()
    check()
  }
}
const reason = computed(() => round.value.traps?.[line.value[wrongAt.value]?.text] || round.value.why)
function next() {
  at.value += 1
  line.value = []
  result.value = null
}
</script>

<template>
  <div data-exercise="blocks" @keydown="onKey">
    <p class="!mb-3 !font-medium !text-fg"><RText :text="round.ask" /></p>
    <div
      data-line
      tabindex="0"
      class="flex min-h-16 flex-wrap items-center gap-1.5 rounded-[14px] bg-bg px-3 py-3 font-mono text-ui focus-visible:outline-2 focus-visible:outline-fg"
      :class="result === 'good' ? '!bg-success/15' : ''"
      aria-live="polite"
      aria-label="Tu línea"
    >
      <button
        v-for="(p, i) in line"
        :key="p.id"
        type="button"
        class="rt-choice rt-appear rounded-lg bg-bg-muted px-2.5 py-1 hover:bg-bg-inset"
        :class="result === 'bad' && i === wrongAt ? 'ring-2 ring-danger' : ''"
        :disabled="result === 'good'"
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
        class="rt-choice rounded-xl bg-bg px-3 py-1.5 font-mono text-ui hover:bg-bg-inset disabled:opacity-25"
        :disabled="used.has(p.id)"
        @click="add(p)"
      >{{ p.text }}</button>
    </div>
    <ExFeedback class="mt-3" :kind="result" :text="result === 'good' ? t('routes.reader.right') : t('routes.reader.pieceWrong')" :why="result === 'bad' ? reason : ''">
      <template v-if="result !== 'good'">
        <button type="button" data-check class="rt-btn rt-btn-solid" :disabled="!line.length" @click="check">{{ t('routes.reader.check') }}</button>
        <button v-if="line.length" type="button" class="rt-btn" @click="remove(line.length - 1)"><Undo2 class="size-4" aria-hidden="true" />{{ t('routes.reader.undo') }}</button>
      </template>
      <button v-else-if="at < rounds.length - 1" type="button" data-next-round class="rt-btn rt-btn-solid ml-auto" @click="next">{{ t('routes.reader.nextRound') }}<ChevronRight class="size-4" aria-hidden="true" /></button>
    </ExFeedback>
  </div>
</template>
