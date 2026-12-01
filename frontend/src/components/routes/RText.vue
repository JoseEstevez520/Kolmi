<script setup>
import { computed } from 'vue'
import { parseMarks } from './marks.js'

// One line of lesson text with the two marks a lesson needs: `code`, and **a word** that takes
// the colour of its concept (**word|blue**), the same one it has in the drawing.
const props = defineProps({ text: { type: String, default: '' } })
const parts = computed(() => parseMarks(props.text))
</script>

<template>
  <span><template v-for="(p, i) in parts" :key="i"><code v-if="p.kind === 'code'" class="rt-code">{{ p.value }}</code><span v-else-if="p.kind === 'word'" class="rt-w" :class="p.color ? `rt-${p.color}` : 'rt-plain'">{{ p.value }}</span><template v-else>{{ p.value }}</template></template></span>
</template>
