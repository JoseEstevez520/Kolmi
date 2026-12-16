<script setup>
import { useI18n } from 'vue-i18n'
import { Button, TruncatedText } from 'elastic-ui'

// The trail as a short horizontal timeline above the input while the map is open: numbered
// steps in visit order, clicking one jumps to its cached view.
defineProps({
  trailViews: { type: Array, default: () => [] },
  currentId: { type: [String, Number], default: null },
})
const emit = defineEmits(['open'])
const { t } = useI18n()
</script>

<template>
  <nav
    v-if="trailViews.length"
    :aria-label="t('explore.trail')"
    class="flex max-w-full items-center gap-1 overflow-x-auto rounded-full bg-surface-raised px-2 py-1.5"
  >
    <Button
      v-for="(view, index) in trailViews"
      :key="`${view.id}|${index}`"
      variant="ghost"
      size="sm"
      :class="[
        'h-7 shrink-0 gap-1.5 rounded-full px-2 font-normal',
        view.id === currentId && 'bg-bg-muted text-fg',
      ]"
      :aria-current="view.id === currentId ? 'step' : undefined"
      :aria-label="`${index + 1}. ${view.title}`"
      @click="emit('open', view.id)"
    >
      <span class="text-meta tabular-nums text-fg-muted">{{ index + 1 }}</span>
      <TruncatedText class="max-w-[4.5rem] text-meta text-fg">{{ view.title }}</TruncatedText>
    </Button>
  </nav>
</template>
