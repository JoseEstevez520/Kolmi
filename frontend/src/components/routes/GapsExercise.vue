<script setup>
import { computed } from 'vue'
import { CodeBlock, CodeGap, CodeGaps } from 'elastic-ui'
import { useGate, useSolution } from './reader.js'
import { gapsSolution } from './solutions.js'
import { splitGaps } from './gaps.js'
import { tokens } from './highlight.js'
import RText from './RText.vue'

// Writing code: the program with gaps to type in, the library's CodeGaps over Kolmi's own
// coloured code. Checking marks the gaps that are wrong and gives the first one's reason, never
// its answer. The gate's total is the number of gaps.
const props = defineProps({
  ask: { type: String, default: '' },
  code: { type: String, required: true }, // with [[id]] where a gap goes
  gaps: { type: Object, required: true }, // { id: { accept: ['…'] | RegExp, why, width? } }
  lang: { type: String, default: 'java' },
  title: { type: String, default: undefined },
})
const gate = useGate()
useSolution(() => gapsSolution(props))
const lines = computed(() => props.code.replace(/\n$/, '').split('\n').map(splitGaps))

function onCheck({ right, total }) {
  if (!gate) return
  if (right < total) gate.wrong()
  gate.setCount(right)
}
</script>

<template>
  <div data-exercise="gaps">
    <p v-if="ask" class="!mb-3 !font-medium !text-fg"><RText :text="ask" /></p>
    <CodeGaps :label="ask || undefined" @check="onCheck">
      <CodeBlock :code="code.replace(/\[\[\w+\]\]/g, '___')" :title="title" wrap class="rt-codeblock !bg-bg">
        <span v-for="(line, i) in lines" :key="i" class="rt-line">
          <template v-for="(part, k) in line" :key="k">
            <CodeGap v-if="part.gap" :name="part.gap" :accept="gaps[part.gap].accept" :why="gaps[part.gap].why" :width="gaps[part.gap].width" />
            <template v-else><span v-for="(tk, j) in tokens(part.text, lang)" :key="j" :class="tk.kind && `rt-tk-${tk.kind}`">{{ tk.text }}</span></template>
          </template>{{ line.length ? '' : ' ' }}
        </span>
      </CodeBlock>
      <template #why="{ why }"><RText :text="why" /></template>
    </CodeGaps>
  </div>
</template>
