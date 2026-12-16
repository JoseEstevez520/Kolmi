<script setup>
import { Button, Tooltip } from 'elastic-ui'
import { askOptionIcon, axisIcon } from '../../lib/explore-icons.js'

// One quiet elicitive question attached to a piece: its axis glyph, then one icon button per
// option with the option's own label as its tooltip and accessible name. No extra copy: the ask
// never blocks the piece and disappears once answered or left.
defineProps({
  ask: { type: Object, required: true },
  disabled: { type: Boolean, default: false },
})
const emit = defineEmits(['answer'])
</script>

<template>
  <div
    class="explore-ask mt-2 flex items-center gap-1"
    role="group"
    :aria-label="ask.prompt"
  >
    <Tooltip :content="ask.prompt">
      <span class="inline-flex size-7 items-center justify-center text-fg-muted">
        <component :is="axisIcon(ask.axis)" class="size-4" :stroke-width="1.6" aria-hidden="true" />
      </span>
    </Tooltip>
    <Tooltip
      v-for="option in ask.options"
      :key="String(option.value)"
      :content="option.label"
    >
      <Button
        variant="ghost"
        size="icon"
        :icon="askOptionIcon(ask.axis, option.value)"
        :disabled="disabled"
        class="size-8 rounded-full bg-bg-muted text-fg-muted hover:bg-bg-inset hover:text-fg"
        :aria-label="option.label"
        :title="option.label"
        @click.stop="emit('answer', option)"
      />
    </Tooltip>
  </div>
</template>
