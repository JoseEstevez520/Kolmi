<script setup>
import { useI18n } from 'vue-i18n'
import { Button, TruncatedText } from 'elastic-ui'
import { exploreIcon } from '../../lib/explore-icons.js'
import { RELATION_LABEL } from '../../lib/explore.js'
import { isIntentEvent } from '../../lib/explore-prefetch.js'

// The side list of related topics. Each row is a piece: clicking selects it and opens the
// gesture bar, the same as clicking a block in the view.
const props = defineProps({
  related: { type: Array, default: () => [] },
  selectedTitle: { type: String, default: null },
  disabled: { type: Boolean, default: false },
})
const emit = defineEmits(['select', 'intent', 'cancel'])
const { t, te } = useI18n()

function relationLabel(relation) {
  const key = `explore.relations.${relation}`
  return te(key) ? t(key) : RELATION_LABEL[relation] || relation || ''
}

function pick(item, event) {
  emit('select', { item, element: event.currentTarget })
}

function intent(item, event) {
  if (isIntentEvent(event)) emit('intent', { item, event })
}
</script>

<template>
  <nav v-if="related.length" :aria-label="t('explore.related')" class="flex w-full flex-col gap-1.5">
    <Button
      v-for="item in related"
      :key="`${item.title}|${item.relation}`"
      variant="ghost"
      size="md"
      :icon="exploreIcon(item.icon)"
      :disabled="disabled"
      :class="[
        'h-auto w-full justify-start gap-2.5 bg-bg-muted px-3 py-2.5 font-normal hover:bg-bg-inset',
        selectedTitle === item.title && 'bg-bg-inset text-fg',
      ]"
      :title="relationLabel(item.relation) ? `${item.title} · ${relationLabel(item.relation)}` : item.title"
      @click="pick(item, $event)"
      @pointerenter="intent(item, $event)"
      @pointerleave="emit('cancel')"
      @pointercancel="emit('cancel')"
      @focus="intent(item, $event)"
      @blur="emit('cancel')"
    >
      <TruncatedText class="min-w-0 flex-1 text-left text-label text-fg">{{ item.title }}</TruncatedText>
      <span v-if="item.relation" class="shrink-0 text-meta text-fg-muted">{{ relationLabel(item.relation) }}</span>
    </Button>
  </nav>
</template>
