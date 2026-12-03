<script setup>
import { computed } from 'vue'
import { CodeBlock } from 'elastic-ui'
import { lineSet, tokens } from './highlight.js'

// The library's code block, coloured, where the lines being talked about stand out and the rest
// steps back.
const props = defineProps({
  code: { type: String, required: true },
  lang: { type: String, default: 'java' },
  title: { type: String, default: undefined },
  highlight: { type: String, default: '' }, // "1,3-5"
})
const marked = computed(() => lineSet(props.highlight))
const lines = computed(() => props.code.replace(/\n$/, '').split('\n').map((l) => tokens(l, props.lang)))
</script>

<template>
  <CodeBlock :code="code" :title="title" wrap class="rt-codeblock w-full text-left">
    <span
      v-for="(line, i) in lines"
      :key="i"
      class="rt-line"
      :class="marked.size && (marked.has(i + 1) ? 'rt-line-on' : 'rt-line-off')"
    ><span v-for="(tk, k) in line" :key="k" :class="tk.kind && `rt-tk-${tk.kind}`">{{ tk.text }}</span>{{ line.length ? '' : ' ' }}</span>
  </CodeBlock>
</template>
