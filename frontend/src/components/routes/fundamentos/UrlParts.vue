<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Check, ChevronRight } from '@lucide/vue'
import { useGate, useSolution } from '../reader.js'
import { urlPartsSolution } from '../solutions.js'
import RText from '../RText.vue'
import RWhy from '../RWhy.vue'

// Take an address apart: a question, and the address itself to tap.
const props = defineProps({
  // [{ ask, scheme, host, port?, path, answer: 'scheme'|'host'|'port'|'path', why: { part: reason } }]
  rounds: { type: Array, required: true },
})
const { t } = useI18n()
const gate = useGate()
const at = ref(0)
const picked = ref(null)
const round = computed(() => props.rounds[at.value])
useSolution(() => urlPartsSolution(round.value))
const right = computed(() => picked.value === round.value.answer)
const parts = computed(() => {
  const r = round.value
  return [
    { id: 'scheme', text: r.scheme },
    { sep: '://' },
    { id: 'host', text: r.host },
    ...(r.port ? [{ sep: ':' }, { id: 'port', text: r.port }] : []),
    { id: 'path', text: r.path },
  ]
})
function pick(id) {
  if (right.value) return
  picked.value = id
  if (id === round.value.answer) gate.setCount(at.value + 1)
  else gate.wrong()
}
function next() {
  at.value += 1
  picked.value = null
}
</script>

<template>
  <div data-exercise="urlparts">
    <p class="!mb-3 !font-medium !text-fg"><RText :text="round.ask" /></p>
    <div :key="at" class="rt-appear flex flex-wrap items-center justify-center rounded-[14px] bg-bg px-2 py-5 font-mono text-lg sm:text-xl">
      <template v-for="(p, i) in parts" :key="i">
        <span v-if="p.sep" class="text-fg-muted">{{ p.sep }}</span>
        <button
          v-else
          type="button"
          :data-part="p.id"
          class="mx-0.5 rounded-xl px-2 py-1.5 font-semibold transition-colors focus-visible:outline-2 focus-visible:outline-fg"
          :class="picked !== p.id ? 'bg-bg-muted hover:bg-bg-inset' : right ? 'bg-success/20' : 'rt-shake bg-danger/15'"
          @click="pick(p.id)"
        >{{ p.text }}</button>
      </template>
    </div>
    <div v-if="picked" :key="`${at}-${picked}`" class="mt-3 flex flex-wrap items-center gap-x-3 gap-y-2 text-label" role="status">
      <span v-if="right" class="inline-flex items-center gap-1.5 text-success"><Check class="size-4" aria-hidden="true" />{{ t('routes.reader.right') }}</span>
      <template v-else>
        <span class="text-danger">{{ t('routes.reader.notThat') }}</span>
        <RWhy :text="round.why[picked]" />
      </template>
      <button v-if="right && at < rounds.length - 1" type="button" data-next-round class="ml-auto inline-flex items-center gap-1 rounded-xl bg-fg px-3.5 py-1.5 font-medium text-bg hover:opacity-90" @click="next">
        {{ t('routes.reader.nextRound') }}<ChevronRight class="size-4" aria-hidden="true" />
      </button>
    </div>
  </div>
</template>
