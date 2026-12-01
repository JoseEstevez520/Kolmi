<script setup>
import { computed, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { CodeBlock } from 'elastic-ui'
import { useGate } from './reader.js'
import { gapRight, splitGaps } from './gaps.js'
import { tokens } from './highlight.js'
import RText from './RText.vue'
import RWhy from './RWhy.vue'

// Writing code: the program with gaps to type in. Checking marks the gaps that are wrong; each
// can say why, and none gives its answer. The gate's total is the number of gaps.
const props = defineProps({
  ask: { type: String, default: '' },
  code: { type: String, required: true }, // with [[id]] where a gap goes
  gaps: { type: Object, required: true }, // { id: { accept: ['…'] | RegExp, why, width? } }
  lang: { type: String, default: 'java' },
  title: { type: String, default: undefined },
})
const { t } = useI18n()
const gate = useGate()
const lines = computed(() => props.code.replace(/\n$/, '').split('\n').map(splitGaps))
const order = computed(() => lines.value.flat().filter((p) => p.gap).map((p) => p.gap))
const typed = reactive({})
const state = reactive({}) // id -> 'good' | 'bad'
const checked = ref(false)

function check() {
  checked.value = true
  for (const id of order.value) state[id] = gapRight(typed[id], props.gaps[id].accept) ? 'good' : 'bad'
  const right = order.value.filter((id) => state[id] === 'good').length
  if (right < order.value.length) gate.wrong()
  gate.setCount(right)
}
const firstBad = computed(() => order.value.find((id) => state[id] === 'bad'))
const all = computed(() => checked.value && !firstBad.value)
const width = (id) => `${props.gaps[id].width || 8}ch`
</script>

<template>
  <form data-exercise="gaps" @submit.prevent="check">
    <p v-if="ask" class="!mb-3 !font-medium !text-fg"><RText :text="ask" /></p>
    <CodeBlock :code="code.replace(/\[\[\w+\]\]/g, '___')" :title="title" class="rt-codeblock !bg-bg">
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
            @input="state[part.gap] = ''"
          />
          <template v-else><span v-for="(tk, j) in tokens(part.text, lang)" :key="j" :class="tk.kind && `rt-tk-${tk.kind}`">{{ tk.text }}</span></template>
        </template>{{ line.length ? '' : ' ' }}
      </span>
    </CodeBlock>
    <div class="mt-3 flex flex-wrap items-center gap-x-3 gap-y-2 text-label" role="status">
      <button v-if="!all" type="submit" data-check class="rounded-xl bg-fg px-4 py-1.5 font-medium text-bg hover:opacity-90">{{ t('routes.reader.check') }}</button>
      <span v-if="all" class="text-success">{{ t('routes.reader.right') }}</span>
      <template v-else-if="firstBad">
        <span class="text-danger">{{ t('routes.reader.gapWrong', { n: order.indexOf(firstBad) + 1 }) }}</span>
        <RWhy :text="gaps[firstBad].why" />
      </template>
    </div>
  </form>
</template>
