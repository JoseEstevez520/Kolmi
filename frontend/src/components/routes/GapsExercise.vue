<script setup>
import { computed, nextTick, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { CodeBlock } from 'elastic-ui'
import { useGate } from './reader.js'
import { gapRight, splitGaps } from './gaps.js'
import { tokens } from './highlight.js'
import ExFeedback from './ExFeedback.vue'
import RText from './RText.vue'

// Writing code: the program with gaps to type in. Checking marks the gaps that are wrong; each
// can say why, and none gives its answer. The gate's total is the number of gaps. Keys: Enter goes
// to the next gap, and checks from the last one.
const props = defineProps({
  ask: { type: String, default: '' },
  code: { type: String, required: true }, // with [[id]] where a gap goes
  gaps: { type: Object, required: true }, // { id: { accept: ['…'] | RegExp, why, width? } }
  lang: { type: String, default: 'java' },
  title: { type: String, default: undefined },
})
const { t } = useI18n()
const gate = useGate()
const root = ref(null)
const lines = computed(() => props.code.replace(/\n$/, '').split('\n').map(splitGaps))
const order = computed(() => lines.value.flat().filter((p) => p.gap).map((p) => p.gap))
const typed = reactive({})
const state = reactive({}) // id -> 'good' | 'bad'
const checked = ref(false)

function check() {
  checked.value = true
  for (const id of order.value) state[id] = gapRight(typed[id], props.gaps[id].accept) ? 'good' : 'bad'
  const right = order.value.filter((id) => state[id] === 'good').length
  if (right < order.value.length) {
    gate.wrong()
    nextTick(() => root.value?.querySelector(`[data-gap="${firstBad.value}"]`)?.focus())
  }
  gate.setCount(right)
}
function enter(id) {
  const open = order.value.slice(order.value.indexOf(id) + 1).find((g) => state[g] !== 'good')
  if (open) root.value.querySelector(`[data-gap="${open}"]`)?.focus()
  else check()
}
const firstBad = computed(() => order.value.find((id) => state[id] === 'bad'))
// Editing a wrong gap clears its mark: only gaps checked and right make the exercise right, so the
// button stays until the new answer is checked.
const all = computed(() => checked.value && order.value.every((id) => state[id] === 'good'))
const width = (id) => `${props.gaps[id].width || 8}ch`
</script>

<template>
  <form ref="root" data-exercise="gaps" @submit.prevent="check">
    <p v-if="ask" class="!mb-3 !font-medium !text-fg"><RText :text="ask" /></p>
    <CodeBlock :code="code.replace(/\[\[\w+\]\]/g, '___')" :title="title" wrap class="rt-codeblock !bg-bg">
      <span v-for="(line, i) in lines" :key="i" class="rt-line">
        <template v-for="(part, k) in line" :key="k">
          <input
            v-if="part.gap"
            v-model="typed[part.gap]"
            type="text"
            class="rt-gap"
            :class="state[part.gap] === 'good' ? 'rt-gap-good' : state[part.gap] === 'bad' ? 'rt-gap-bad' : ''"
            :style="{ width: width(part.gap) }"
            :readonly="state[part.gap] === 'good'"
            :data-gap="part.gap"
            :aria-label="`${t('routes.reader.gap')} ${order.indexOf(part.gap) + 1}`"
            :aria-invalid="state[part.gap] === 'bad'"
            autocapitalize="off"
            autocomplete="off"
            autocorrect="off"
            spellcheck="false"
            @focus="$event.target.select()"
            @keydown.enter.prevent="enter(part.gap)"
            @input="state[part.gap] = ''"
          />
          <template v-else><span v-for="(tk, j) in tokens(part.text, lang)" :key="j" :class="tk.kind && `rt-tk-${tk.kind}`">{{ tk.text }}</span></template>
        </template>{{ line.length ? '' : ' ' }}
      </span>
    </CodeBlock>
    <ExFeedback
      class="mt-3"
      :kind="all ? 'good' : firstBad ? 'bad' : ''"
      :text="all ? t('routes.reader.right') : t('routes.reader.gapWrong', { n: order.indexOf(firstBad) + 1 })"
      :why="firstBad ? gaps[firstBad].why : ''"
    >
      <button v-if="!all" type="submit" data-check class="rt-btn rt-btn-solid">{{ t('routes.reader.check') }}</button>
    </ExFeedback>
  </form>
</template>
