<script setup>
import { Button } from 'elastic-ui'

// One quiet elicitive question attached to a piece: a short proposition and two library
// buttons. No extra copy: the ask never blocks the piece and disappears once answered or left.
defineProps({
  ask: { type: Object, required: true },
  disabled: { type: Boolean, default: false },
})
const emit = defineEmits(['answer'])
</script>

<template>
  <div
    class="explore-ask mt-2 flex flex-wrap items-center gap-1.5"
    role="group"
    :aria-label="ask.prompt"
  >
    <span class="text-meta text-fg-muted">{{ ask.prompt }}</span>
    <Button
      v-for="option in ask.options"
      :key="String(option.value)"
      variant="ghost"
      size="sm"
      :disabled="disabled"
      class="rounded-full bg-bg-muted px-2.5 text-meta hover:bg-bg-inset"
      @click.stop="emit('answer', option)"
    >
      {{ option.label }}
    </Button>
  </div>
</template>
