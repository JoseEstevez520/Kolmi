<script setup>
import { useI18n } from 'vue-i18n'
import { Card, CardDescription, CardHeader, CardTitle, StatusText, Tooltip, TruncatedText } from 'elastic-ui'
import { exploreIcon, relationIcon } from '../../lib/explore-icons.js'
import { RELATION_LABEL } from '../../lib/explore.js'
import { isIntentEvent } from '../../lib/explore-prefetch.js'

// The branch cards under a view: each related topic is a card with its icon, title, one-line
// blurb and small relation glyph with its tooltip. Clicking opens that branch; the whole card is
// a piece for the right-click menu.
const props = defineProps({
  related: { type: Array, default: () => [] },
  disabled: { type: Boolean, default: false },
  busyTitle: { type: String, default: '' },
})
const emit = defineEmits(['open', 'intent', 'cancel'])
const { t, te } = useI18n()

function relationLabel(relation) {
  const key = `explore.relations.${relation}`
  return te(key) ? t(key) : RELATION_LABEL[relation] || relation || ''
}

function relatedLabel(item) {
  const relation = relationLabel(item.relation)
  return relation ? `${item.title} · ${relation}` : item.title
}

function open(item, event) {
  if (props.disabled || props.busyTitle) return
  emit('open', { item, event })
}

function intent(item, event) {
  if (isIntentEvent(event)) emit('intent', { item, event })
}
</script>

<template>
  <nav
    v-if="related.length"
    :aria-label="t('explore.related')"
    class="explore-related mt-10 w-full"
  >
    <div class="grid gap-3 sm:grid-cols-2">
      <Card
        v-for="item in related"
        :key="`${item.title}|${item.relation}`"
        as="button"
        type="button"
        size="sm"
        class="h-full text-left"
        :disabled="disabled || Boolean(busyTitle)"
        :aria-busy="busyTitle === item.title ? 'true' : undefined"
        :data-explore-related="item.title"
        :aria-label="relatedLabel(item)"
        @click="open(item, $event)"
        @pointerenter="intent(item, $event)"
        @pointerleave="emit('cancel')"
        @pointercancel="emit('cancel')"
        @focus="intent(item, $event)"
        @blur="emit('cancel')"
      >
        <CardHeader class="gap-1.5">
          <div class="flex items-start justify-between gap-2">
            <component
              :is="exploreIcon(item.icon)"
              class="size-5 shrink-0 text-fg-secondary"
              :stroke-width="1.6"
              aria-hidden="true"
            />
            <Tooltip v-if="item.relation" :content="relationLabel(item.relation)" side="top">
              <span class="inline-flex shrink-0 items-center text-fg-muted" aria-hidden="true">
                <component :is="relationIcon(item.relation)" class="size-3.5" :stroke-width="1.6" />
              </span>
            </Tooltip>
          </div>
          <CardTitle>{{ item.title }}</CardTitle>
          <CardDescription v-if="item.blurb" class="min-w-0">
            <TruncatedText>{{ item.blurb }}</TruncatedText>
          </CardDescription>
          <StatusText
            v-if="busyTitle === item.title"
            :text="t('explore.gestures.working')"
            working
            class="text-meta"
          />
        </CardHeader>
      </Card>
    </div>
  </nav>
</template>
