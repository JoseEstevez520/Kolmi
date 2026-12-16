<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Check, ChevronRight, X } from '@lucide/vue'
import { useGate, useSolution } from '../reader.js'
import { exceptionTraceSolution } from '../solutions.js'
import ExFeedback from '../ExFeedback.vue'
import RText from '../RText.vue'
import { tokens } from './highlight.js'

// «Follow the exception»: a request, the code it goes through (controller, service…) and three
// questions in order: which line throws, who catches it, what the response is. Lines are picked on
// the code itself. A wrong pick is marked and gives a hint about what to look at, never the answer.
// A round where nothing fails is answered with «none». The words and the code come from the data.
const props = defineProps({
  // [{ ask, files: [{ name, lines: [string] }], throwAt: [file, line] | null, catchAt: [file, line] | null,
  //    status, codes?, hints?: { throw, catch, status }, outcome }]
  rounds: { type: Array, required: true },
  labels: { type: Object, default: () => ({}) }, // { throw, catch, status, none, nobody, thrown, caught }
})
const { t } = useI18n()
const gate = useGate()
const at = ref(0)
const stage = ref('throw') // throw | catch | status
const thrown = ref(null)
const caught = ref(null)
const tried = ref([])
const status = ref(null)
const shaking = ref('')
const message = ref(null)
const done = ref(false)

const round = computed(() => props.rounds[at.value])
useSolution(() => exceptionTraceSolution(round.value, props.labels))
const key = (file, line) => `${file}:${line}`
const right = computed(() => ({
  throw: round.value.throwAt ? key(...round.value.throwAt) : 'none',
  catch: round.value.catchAt ? key(...round.value.catchAt) : 'nobody',
}))
const codes = computed(() => round.value.codes || [200, 400, 404, 500])

function hint(which, picked) {
  const h = round.value.hints && round.value.hints[which]
  return h && typeof h === 'object' ? h[picked] || h.default || '' : h || ''
}
function miss(which, picked) {
  tried.value = [...tried.value, picked]
  message.value = { why: hint(which, picked) }
  shaking.value = picked
  setTimeout(() => (shaking.value = ''), 320)
  gate.wrong()
}
function choose(k) {
  if (done.value || stage.value === 'status' || tried.value.includes(k)) return
  const which = stage.value
  if (k !== right.value[which]) return miss(which, k)
  message.value = null
  tried.value = []
  if (which === 'throw') {
    thrown.value = k === 'none' ? null : k
    stage.value = round.value.throwAt ? 'catch' : 'status'
  } else {
    caught.value = k === 'nobody' ? null : k
    stage.value = 'status'
  }
}
function pickCode(c) {
  if (done.value || stage.value !== 'status' || tried.value.includes(c)) return
  if (c !== round.value.status) return miss('status', String(c))
  status.value = c
  done.value = true
  message.value = null
  gate.setCount(at.value + 1)
}
function next() {
  at.value += 1
  stage.value = 'throw'
  thrown.value = caught.value = status.value = message.value = null
  tried.value = []
  done.value = false
}
function onKey(e) {
  if (e.key === 'Enter' && done.value && at.value < props.rounds.length - 1 && !e.target.closest?.('[data-next-round]')) {
    e.preventDefault()
    next()
  }
}
const clickable = (line) => !done.value && stage.value !== 'status' && line.trim() !== ''
const mark = (k) => (k === thrown.value ? 'thrown' : k === caught.value ? 'caught' : tried.value.includes(k) ? 'tried' : '')
const triedCode = (c) => stage.value === 'status' && tried.value.includes(String(c))
</script>

<template>
  <div data-exercise="trace" @keydown="onKey">
    <div v-if="rounds.length > 1" class="mb-2 flex items-center gap-1.5" aria-hidden="true">
      <span v-for="(_, n) in rounds" :key="n" class="h-1.5 rounded-full transition-all duration-300" :class="n < at || (n === at && done) ? 'w-6 bg-success' : n === at ? 'w-6 bg-fg' : 'w-3 bg-bg-inset'" />
    </div>
    <div :key="at" class="rt-appear grid gap-3">
      <p class="!m-0 !font-medium !text-fg"><RText :text="round.ask" /></p>
      <div class="grid gap-3" :class="round.files.length > 1 ? 'md:grid-cols-2' : ''">
        <div v-for="(f, fi) in round.files" :key="fi" class="overflow-hidden rounded-[14px] bg-bg-muted">
          <div class="px-3.5 pt-2 font-mono text-meta text-fg-muted">{{ f.name }}</div>
          <div class="grid overflow-x-auto py-1.5 font-mono text-[11.5px] leading-normal">
            <template v-for="(line, li) in f.lines" :key="li">
              <button
                v-if="clickable(line)"
                type="button"
                class="rt-trace-line flex w-full items-center gap-2 px-3 py-px text-left hover:bg-bg-inset"
                :class="[mark(key(fi, li)) === 'tried' && 'bg-danger/10 opacity-60', shaking === key(fi, li) && 'rt-shake']"
                :aria-label="line.trim()"
                @click="choose(key(fi, li))"
              >
                <span class="min-w-0 flex-1 whitespace-pre"><span v-for="(tk, k) in tokens(line)" :key="k" :class="tk.kind && `rt-tk-${tk.kind}`">{{ tk.text }}</span></span>
                <X v-if="mark(key(fi, li)) === 'tried'" class="size-4 flex-none text-danger" aria-hidden="true" />
              </button>
              <div v-else class="flex w-full items-center gap-2 px-3 py-px" :class="[mark(key(fi, li)) === 'thrown' && 'bg-danger/15', mark(key(fi, li)) === 'caught' && 'bg-success/15']">
                <span class="min-w-0 flex-1 whitespace-pre"><span v-for="(tk, k) in tokens(line)" :key="k" :class="tk.kind && `rt-tk-${tk.kind}`">{{ tk.text }}</span>{{ line ? '' : ' ' }}</span>
                <span v-if="mark(key(fi, li)) === 'thrown'" class="flex-none font-sans text-meta font-semibold text-danger">{{ labels.thrown }}</span>
                <span v-else-if="mark(key(fi, li)) === 'caught'" class="flex-none font-sans text-meta font-semibold text-success">{{ labels.caught }}</span>
              </div>
            </template>
          </div>
        </div>
      </div>

      <div class="flex flex-wrap items-center gap-2">
        <span class="font-semibold text-fg"><RText :text="labels[done ? 'status' : stage]" /></span>
        <template v-if="stage === 'throw' || stage === 'catch'">
          <button
            type="button"
            class="rt-choice rounded-[14px] bg-bg px-3.5 py-1.5 hover:bg-bg-inset"
            :class="[tried.includes(stage === 'throw' ? 'none' : 'nobody') && 'opacity-50', shaking === (stage === 'throw' ? 'none' : 'nobody') && 'rt-shake']"
            :disabled="tried.includes(stage === 'throw' ? 'none' : 'nobody')"
            @click="choose(stage === 'throw' ? 'none' : 'nobody')"
          >{{ stage === 'throw' ? labels.none : labels.nobody }}</button>
        </template>
        <template v-else>
          <button
            v-for="c in codes"
            :key="c"
            type="button"
            class="rt-choice rounded-[14px] px-3.5 py-1.5 font-mono font-semibold"
            :class="[status === c ? 'bg-success/15' : triedCode(c) ? 'bg-danger/10 opacity-60' : done ? 'bg-bg opacity-50' : 'bg-bg hover:bg-bg-inset', shaking === String(c) && 'rt-shake']"
            :disabled="done || triedCode(c)"
            @click="pickCode(c)"
          >{{ c }}</button>
        </template>
      </div>
    </div>
    <ExFeedback
      v-if="message || done"
      :key="`${at}-${done}-${tried.length}`"
      class="mt-3"
      :kind="done ? 'good' : 'bad'"
      :text="done ? t('routes.reader.right') : t('routes.reader.notThat')"
      :why="done ? round.outcome : message.why"
    >
      <button v-if="done && at < rounds.length - 1" type="button" data-next-round class="rt-btn rt-btn-solid ml-auto" @click="next">{{ t('routes.reader.nextRound') }}<ChevronRight class="size-4" aria-hidden="true" /></button>
    </ExFeedback>
  </div>
</template>
