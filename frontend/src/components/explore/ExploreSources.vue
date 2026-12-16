<script setup>
import { Badge } from 'elastic-ui'
import { SOURCE_ICONS, sourceIcon } from '../../lib/explore-icons.js'

// A view's source chips: one real item each, linking out, with the kind of thing it is as the
// icon and where it came from in the title.
defineProps({ sources: { type: Array, default: () => [] } })
</script>

<template>
  <div v-if="sources.length" class="flex flex-wrap gap-2">
    <a
      v-for="source in sources"
      :key="`${source.url}|${source.title}`"
      :href="source.url"
      target="_blank"
      rel="noopener noreferrer"
      :title="[source.title, source.via].filter(Boolean).join(' · ')"
      class="inline-flex max-w-full rounded-full no-underline focus-ring"
    >
      <Badge variant="outline" size="sm" :icon="SOURCE_ICONS[source.kind] || sourceIcon(source.kind)">
        {{ source.title }}
      </Badge>
    </a>
  </div>
</template>
