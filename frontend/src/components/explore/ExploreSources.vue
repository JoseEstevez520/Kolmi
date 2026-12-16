<script setup>
import { Badge, Tooltip } from 'elastic-ui'
import { SOURCE_ICONS, sourceIcon } from '../../lib/explore-icons.js'
import { safeLinkUrl, sourceTooltip, sourceViaLabel } from '../../lib/explore-sources.js'

// A view's source chips: one real item each, linking out, with the kind of thing it is as the
// icon and where it came from in a hover/focus tooltip with its snippet and provider.
defineProps({ sources: { type: Array, default: () => [] } })

const sourceHref = (source) => safeLinkUrl(source?.url)
</script>

<template>
  <div v-if="sources.length" class="flex flex-wrap gap-2">
    <Tooltip
      v-for="source in sources"
      :key="`${source.url}|${source.title}`"
      :content="sourceTooltip(source)"
      side="bottom"
    >
      <component
        :is="sourceHref(source) ? 'a' : 'span'"
        :href="sourceHref(source) || undefined"
        :target="sourceHref(source) ? '_blank' : undefined"
        :rel="sourceHref(source) ? 'noopener noreferrer' : undefined"
        class="inline-flex max-w-full rounded-full no-underline focus-ring"
      >
        <Badge variant="outline" size="sm" :icon="SOURCE_ICONS[source.kind] || sourceIcon(source.kind)">
          {{ source.title }}
        </Badge>
      </component>
      <template #content>
        <span class="flex max-w-64 flex-col gap-1">
          <span v-if="source.snippet" class="leading-snug">{{ source.snippet }}</span>
          <span class="text-fg-muted">{{ sourceViaLabel(source) }}</span>
        </span>
      </template>
    </Tooltip>
  </div>
</template>
