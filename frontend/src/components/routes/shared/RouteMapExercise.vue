<script setup>
import { computed, reactive } from 'vue'
import { useI18n } from 'vue-i18n'
import { Check, X } from '@lucide/vue'
import { useGate, useSolution } from '../reader.js'
import { routeMapSolution } from '../solutions.js'
import ExFeedback from '../ExFeedback.vue'
import RCode from '../RCode.vue'
import RText from '../RText.vue'

// «The map of routes»: some classes, and a list of addresses. Say which ones Spring will answer
// and which will be a 404. The gate counts the rows that are right.
const props = defineProps({
  note: { type: String, default: '' },
  files: { type: Array, required: true }, // [{ name, code }]
  candidates: { type: Array, required: true }, // [{ url, works, why }]
})
const { t } = useI18n()
const gate = useGate()
useSolution(() => routeMapSolution(props))
const answers = reactive(props.candidates.map(() => null)) // true | false | null
const state = reactive(props.candidates.map(() => '')) // '' | 'good' | 'bad'
const first = computed(() => state.findIndex((s) => s === 'bad'))
const all = computed(() => state.every((s) => s === 'good'))

function set(i, value) {
  if (state[i] === 'good') return
  answers[i] = value
  state[i] = ''
}
function check() {
  props.candidates.forEach((c, i) => {
    if (state[i] !== 'good') state[i] = answers[i] === c.works ? 'good' : 'bad'
  })
  if (state.some((s) => s === 'bad')) gate.wrong()
  gate.setCount(state.filter((s) => s === 'good').length)
}
</script>

<template>
  <div data-exercise="routemap">
    <p v-if="note" class="!mb-2 !text-fg-secondary"><RText :text="note" /></p>
    <div class="mb-3 grid gap-2 sm:grid-cols-2">
      <RCode v-for="f in files" :key="f.name" :code="f.code" :title="f.name" class="rt-small !bg-bg" />
    </div>
    <ul class="grid gap-1.5">
      <li v-for="(c, i) in candidates" :key="c.url" class="flex items-center gap-3 rounded-[14px] bg-bg px-3.5 py-2" :class="state[i] === 'bad' && 'rt-shake'">
        <span class="flex-1 font-mono text-ui">{{ c.url }}</span>
        <span class="flex gap-1.5">
          <button type="button" class="rt-btn !px-3 !py-1" :class="answers[i] === true && '!bg-fg !text-bg'" :disabled="state[i] === 'good'" :data-answer="'yes'" @click="set(i, true)">Responde</button>
          <button type="button" class="rt-btn !px-3 !py-1" :class="answers[i] === false && '!bg-fg !text-bg'" :disabled="state[i] === 'good'" :data-answer="'no'" @click="set(i, false)">404</button>
        </span>
        <Check v-if="state[i] === 'good'" class="size-4 flex-none text-success" aria-label="Bien" />
        <X v-else-if="state[i] === 'bad'" class="size-4 flex-none text-danger" aria-label="Mal" />
        <span v-else class="size-4 flex-none" />
      </li>
    </ul>
    <ExFeedback class="mt-3" :kind="all ? 'good' : first >= 0 ? 'bad' : ''" :text="all ? t('routes.reader.right') : t('routes.reader.notThat')" :why="first >= 0 ? candidates[first].why : ''">
      <button v-if="!all" type="button" data-check class="rt-btn rt-btn-solid" :disabled="answers.some((a) => a === null)" @click="check">{{ t('routes.reader.check') }}</button>
    </ExFeedback>
  </div>
</template>
