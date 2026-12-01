<script setup>
import { computed } from 'vue'

// One line of lesson text with the two marks a lesson needs: `code`, and **a word** that takes
// the colour of its concept (**word|blue**), the same one it has in the drawing.
const props = defineProps({ text: { type: String, default: '' } })
const parts = computed(() =>
  props.text
    .split(/(`[^`]+`|\*\*[^*]+\*\*)/)
    .filter(Boolean)
    .map((p) => {
      if (p.startsWith('`')) return { kind: 'code', value: p.slice(1, -1) }
      if (!p.startsWith('**')) return { kind: 'text', value: p }
      const [value, color] = p.slice(2, -2).split('|')
      return { kind: 'word', value, color }
    }),
)
</script>

<template>
  <span><template v-for="(p, i) in parts" :key="i"><code v-if="p.kind === 'code'" class="rt-code">{{ p.value }}</code><span v-else-if="p.kind === 'word'" class="rt-w" :class="p.color ? `rt-${p.color}` : 'rt-plain'">{{ p.value }}</span><template v-else>{{ p.value }}</template></template></span>
</template>
