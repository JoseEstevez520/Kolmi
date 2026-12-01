<script setup>
import { computed, onBeforeUnmount, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Check, ChevronRight, Server, Unplug } from '@lucide/vue'
import { useGate } from '../../../components/routes/reader.js'
import { reducedMotion } from '../../../components/routes/scroll.js'
import RBrowser from '../../../components/routes/RBrowser.vue'
import RWhy from '../../../components/routes/RWhy.vue'

// «Try the application»: you see what the application has and where it waits, the browser is
// about to ask for an address, and you say what will come back. Guess right and the request
// travels there and back.
const props = defineProps({
  routes: { type: Array, required: true }, // [{ path, page }]
  port: { type: String, default: '8080' },
  rounds: { type: Array, required: true }, // [{ url, path, answer: '200'|'404'|'none', why: { guess: reason } }]
})
const { t } = useI18n()
const gate = useGate()
const choices = [
  { id: '200', label: 'Llega una página (200)' },
  { id: '404', label: 'Responde 404' },
  { id: 'none', label: 'No se puede conectar' },
]
const at = ref(0)
const guess = ref(null)
const phase = ref('ask') // ask | going | there | back
const round = computed(() => props.rounds[at.value])
const right = computed(() => guess.value === round.value.answer)
const page = computed(() => props.routes.find((r) => r.path === round.value.path)?.page)
let timers = []
const later = (fn, ms) => timers.push(setTimeout(fn, reducedMotion() ? 0 : ms))
onBeforeUnmount(() => timers.forEach(clearTimeout))

function pick(id) {
  if (phase.value !== 'ask') return
  guess.value = id
  if (id !== round.value.answer) return gate.wrong()
  phase.value = 'going'
  later(() => (phase.value = 'there'), 700)
  later(() => {
    phase.value = 'back'
    gate.setCount(at.value + 1)
  }, 1500)
}
function next() {
  at.value += 1
  guess.value = null
  phase.value = 'ask'
}
const reached = computed(() => ['there', 'back'].includes(phase.value) && round.value.answer !== 'none')
</script>

<template>
  <div data-exercise="tryapp">
    <div class="grid items-stretch gap-2 sm:grid-cols-[1fr_5rem_1fr]">
      <div class="rt-blue">
        <RBrowser :url="round.url" :lit="phase === 'ask'" class="!h-full !bg-bg [&>div]:!bg-bg-muted">
          <div class="grid h-24 place-items-center text-center">
            <template v-if="phase === 'back'">
              <span v-if="round.answer === '200'" class="rt-appear text-xl font-bold">{{ page }}</span>
              <span v-else-if="round.answer === '404'" class="rt-appear"><b class="block text-2xl">404</b><span class="text-label text-fg-muted">No encontrado</span></span>
              <span v-else class="rt-appear grid justify-items-center gap-1"><Unplug class="size-7 text-danger" aria-hidden="true" /><span class="text-label">No se puede conectar</span></span>
            </template>
            <span v-else class="text-fg-muted">¿…?</span>
          </div>
        </RBrowser>
      </div>
      <div class="relative hidden sm:block">
        <span class="absolute inset-x-0 top-1/2 h-0.5 bg-bg-inset" />
        <span v-if="phase === 'going'" class="rt-packet rt-blue rt-go top-1/2">GET</span>
        <span v-if="phase === 'back' && round.answer !== 'none'" :key="at" class="rt-packet rt-pink rt-back-once top-1/2">{{ round.answer }}</span>
      </div>
      <div class="rt-violet rounded-[18px] bg-bg p-3">
        <div class="mb-2 flex items-center gap-2 text-label font-semibold">
          <Server class="size-4" aria-hidden="true" />Tu aplicación
          <span class="rt-part rt-cyan ml-auto !rounded-full px-2.5 font-mono">puerto {{ port }}</span>
        </div>
        <div class="grid gap-1.5">
          <div v-for="r in routes" :key="r.path" class="rt-part rt-violet rt-move flex justify-between gap-2 px-3 py-1.5 text-label" :class="reached && r.path === round.path ? 'rt-lit' : ''">
            <span class="font-mono font-semibold">{{ r.path }}</span><span class="truncate text-fg-secondary">{{ r.page }}</span>
          </div>
        </div>
      </div>
    </div>
    <p class="!mb-2 !mt-3 !font-medium !text-fg">¿Qué pasará al abrir esa dirección?</p>
    <div class="flex flex-wrap gap-2">
      <button
        v-for="c in choices"
        :key="c.id"
        type="button"
        :data-guess="c.id"
        class="rounded-xl px-4 py-2 text-label font-medium transition-colors focus-visible:outline-2 focus-visible:outline-fg"
        :class="guess !== c.id ? 'bg-bg hover:bg-bg-inset' : right ? 'bg-success/20' : 'rt-shake bg-danger/15'"
        @click="pick(c.id)"
      >{{ c.label }}</button>
    </div>
    <div v-if="guess" :key="`${at}-${guess}`" class="mt-3 flex min-h-7 flex-wrap items-center gap-x-3 gap-y-2 text-label" role="status">
      <template v-if="!right">
        <span class="text-danger">{{ t('routes.reader.notThat') }}</span>
        <RWhy :text="round.why[guess]" />
      </template>
      <template v-else-if="phase === 'back'">
        <span class="inline-flex items-center gap-1.5 text-success"><Check class="size-4" aria-hidden="true" />{{ t('routes.reader.right') }}</span>
        <RWhy :text="round.why[guess]" />
        <button v-if="at < rounds.length - 1" type="button" data-next-round class="ml-auto inline-flex items-center gap-1 rounded-xl bg-fg px-3.5 py-1.5 font-medium text-bg hover:opacity-90" @click="next">
          {{ t('routes.reader.nextRound') }}<ChevronRight class="size-4" aria-hidden="true" />
        </button>
      </template>
    </div>
  </div>
</template>
