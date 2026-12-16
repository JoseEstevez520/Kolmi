<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Check, ChevronRight, X } from '@lucide/vue'
import { useGate, useSolution } from '../reader.js'
import { pagePickSolution } from '../solutions.js'
import ExFeedback from '../ExFeedback.vue'
import RCode from '../RCode.vue'
import RText from '../RText.vue'
import PageEls from './PageEls.vue'
import { flat, modelLines, render, source } from './engine.js'
import { toModel } from './models.js'

// «Which page comes out?»: the lines that fill the Model and the template are on screen, and the
// answers are three pages, each drawn from the same template with the data it would have if you
// had read the Model in a particular way. Pick the one Thymeleaf really makes.
const props = defineProps({
  // [{ ask, nodes, model, fragments?, wrong: [{ model, why }], right: 0-2 (where the right page goes), why }]
  rounds: { type: Array, required: true },
  file: { type: String, default: '' }, // the template's file name
  methodTitle: { type: String, default: '' },
  noModel: { type: String, default: '' }, // what the method box says when it adds nothing
})
const { t } = useI18n()
const gate = useGate()
// The models come as lists of pairs, to keep their order.
const rounds = props.rounds.map((r) => ({ ...r, model: toModel(r.model), wrong: r.wrong.map((w) => ({ ...w, model: toModel(w.model) })) }))
const at = ref(0)
const picked = ref([])
const last = ref(null)
const shaking = ref(-1)

const round = computed(() => rounds[at.value])
// The three pages of this round, the right one where the round says.
const pages = computed(() => {
  const r = round.value
  const good = { ok: true, els: render(r.nodes, r.model, r.fragments), why: r.why }
  const bad = r.wrong.map((w) => ({ ok: false, els: render(r.nodes, w.model, r.fragments), why: w.why }))
  const list = [...bad]
  list.splice(r.right ?? 0, 0, good)
  return list
})
useSolution(() => pagePickSolution(pages.value))
const solved = computed(() => picked.value.some((i) => pages.value[i].ok))
const code = computed(() => {
  const lines = modelLines(round.value.model)
  return lines.length ? lines.join('\n') : props.noModel
})

function pick(i) {
  if (solved.value || picked.value.includes(i)) return
  picked.value = [...picked.value, i]
  last.value = i
  if (pages.value[i].ok) return gate.setCount(at.value + 1)
  gate.wrong()
  shaking.value = i
  setTimeout(() => (shaking.value = -1), 320)
}
function next() {
  at.value += 1
  picked.value = []
  last.value = null
}
const state = (i) => (!picked.value.includes(i) ? '' : pages.value[i].ok ? 'good' : 'bad')

// The same page twice would not be a choice: a round is only valid when its three differ.
if (import.meta.env?.DEV) {
  rounds.forEach((r, n) => {
    const seen = new Set([JSON.stringify(flat(render(r.nodes, r.model, r.fragments))), ...r.wrong.map((w) => JSON.stringify(flat(render(r.nodes, w.model, r.fragments))))])
    if (seen.size !== r.wrong.length + 1) console.warn(`PagePickExercise: round ${n + 1} has two equal pages`)
  })
}
</script>

<template>
  <div data-exercise="pagepick">
    <div v-if="rounds.length > 1" class="mb-2 flex items-center gap-1.5" aria-hidden="true">
      <span v-for="(_, n) in rounds" :key="n" class="h-1.5 rounded-full transition-all duration-300" :class="n < at || (n === at && solved) ? 'w-6 bg-success' : n === at ? 'w-6 bg-fg' : 'w-3 bg-bg-inset'" />
    </div>
    <div :key="at" class="rt-appear">
      <p class="!mb-3 !font-medium !text-fg"><RText :text="round.ask" /></p>
      <div class="mb-3 grid gap-2">
        <RCode :code="code" :title="methodTitle" class="rt-small !bg-bg" />
        <RCode :code="source(round.nodes)" lang="thymeleaf" :title="file" class="rt-small !bg-bg" />
      </div>
      <div class="grid gap-2 sm:grid-cols-3" role="group" :aria-label="round.ask">
        <button
          v-for="(p, i) in pages"
          :key="i"
          type="button"
          class="rt-choice relative block w-full rounded-[14px] p-3 pt-8 text-left"
          :class="[state(i) === 'good' ? 'bg-success/15' : state(i) === 'bad' ? 'bg-danger/10' : 'bg-bg hover:bg-bg-inset', shaking === i && 'rt-shake', solved && !state(i) && 'opacity-50']"
          :aria-pressed="picked.includes(i)"
          :disabled="solved && !state(i)"
          :data-page="i"
          @click="pick(i)"
        >
          <span class="absolute left-3 top-2.5 grid size-6 place-items-center rounded-full text-label font-semibold" :class="state(i) === 'good' ? 'bg-success text-bg' : 'bg-bg-inset'">{{ 'ABC'[i] }}</span>
          <Check v-if="state(i) === 'good'" class="absolute right-3 top-3 size-5 text-success" aria-label="Correcto" />
          <X v-else-if="state(i) === 'bad'" class="absolute right-3 top-3 size-5 text-danger" aria-label="Incorrecto" />
          <span class="block min-h-20 rounded-lg bg-bg px-2.5 py-2 text-left">
            <PageEls :els="p.els" />
            <span v-if="!p.els.length" class="text-meta italic text-fg-muted">La página no tiene nada</span>
          </span>
        </button>
      </div>
    </div>
    <ExFeedback v-if="last !== null" :key="`${at}-${last}`" class="mt-3" :kind="solved ? 'good' : 'bad'" :text="solved ? t('routes.reader.right') : t('routes.reader.notThat')" :why="pages[last].why">
      <button v-if="solved && at < rounds.length - 1" type="button" data-next-round class="rt-btn rt-btn-solid ml-auto inline-flex items-center gap-1" @click="next">{{ t('routes.reader.nextRound') }}<ChevronRight class="size-4" aria-hidden="true" /></button>
    </ExFeedback>
  </div>
</template>
