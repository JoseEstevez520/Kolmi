<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { ChevronRight, Database } from '@lucide/vue'
import { useGate, useSolution } from '../reader.js'
import { traceSolution } from '../solutions.js'
import ExFeedback from '../ExFeedback.vue'
import RCode from '../RCode.vue'

// «Follow the request through the code»: a program and its memory (the values its objects keep),
// and a queue of requests. Before each one runs you say what it answers; then the code lights up,
// the memory changes and the answer comes out. The point is what stays between requests.
const props = defineProps({
  code: { type: String, required: true },
  memory: { type: Object, required: true }, // { name: initial value }, shown as the program's memory
  title: { type: String, default: 'Memoria del programa' },
  steps: { type: Array, required: true }, // [{ request, lines, after: { name: value }, response, options: [], why }]
})
const { t } = useI18n()
const gate = useGate()
const at = ref(0)
const picked = ref(null)
const done = ref(0) // steps already run
const mem = ref({ ...props.memory })
const changed = ref([])

const step = computed(() => props.steps[at.value])
useSolution(() => traceSolution(step.value))
const right = computed(() => picked.value !== null && picked.value === step.value.response)
const ran = computed(() => done.value > at.value)
const last = computed(() => at.value === props.steps.length - 1)

function pick(option) {
  if (ran.value) return
  picked.value = option
  if (option !== step.value.response) return gate.wrong()
  changed.value = Object.keys(step.value.after).filter((k) => step.value.after[k] !== mem.value[k])
  mem.value = { ...mem.value, ...step.value.after }
  done.value = at.value + 1
  gate.setCount(done.value)
}
function next() {
  at.value += 1
  picked.value = null
  changed.value = []
}
</script>

<template>
  <div data-exercise="trace">
    <div class="grid items-start gap-3 md:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)]">
      <RCode :code="code" :highlight="ran ? step.lines : ''" class="rt-small !bg-bg" />

      <div class="grid min-w-0 grid-cols-[minmax(0,1fr)] gap-3">
        <div class="rounded-[18px] bg-bg p-3">
          <div class="mb-2 flex items-center gap-2 text-label font-semibold"><Database class="size-4" aria-hidden="true" />{{ title }}</div>
          <div class="grid gap-1.5">
            <div v-for="(value, name) in mem" :key="name" class="rt-part rt-cyan flex items-center justify-between gap-2 px-3 py-1.5" :class="changed.includes(name) && 'rt-lit'">
              <span class="font-mono text-label text-fg-secondary">{{ name }}</span>
              <span :key="value" class="rt-appear font-mono text-ui font-bold">{{ value }}</span>
            </div>
          </div>
        </div>

        <div class="rounded-[18px] bg-bg p-3">
          <p class="!mb-1 text-label text-fg-muted">Petición {{ at + 1 }} de {{ steps.length }}</p>
          <p class="!mb-3 font-mono text-ui font-semibold">{{ step.request }}</p>
          <p class="!mb-2 text-label font-medium">¿Qué contesta?</p>
          <div class="flex flex-wrap gap-2">
            <button
              v-for="o in step.options"
              :key="o"
              type="button"
              :data-option="o"
              class="rounded-xl px-3.5 py-1.5 text-label font-medium transition-colors focus-visible:outline-2 focus-visible:outline-fg"
              :class="picked !== o ? 'bg-bg-muted hover:bg-bg-inset' : right ? 'bg-success/20' : 'rt-shake bg-danger/15'"
              :disabled="ran"
              @click="pick(o)"
            >{{ o }}</button>
          </div>
        </div>
      </div>
    </div>

    <ExFeedback class="mt-3" :kind="picked === null ? '' : right ? 'good' : 'bad'" :text="right ? t('routes.reader.right') : t('routes.reader.notThat')" :why="picked === null ? '' : right ? step.why : (step.wrong?.[picked] ?? '')">
      <button v-if="ran && !last" type="button" data-next-step class="rt-btn rt-btn-solid ml-auto inline-flex items-center gap-1" @click="next">
        {{ t('routes.reader.nextRound') }}<ChevronRight class="size-4" aria-hidden="true" />
      </button>
    </ExFeedback>
  </div>
</template>
