<script setup>
import { useI18n } from 'vue-i18n'
import { Button, Popover, PopoverContent, PopoverTrigger } from 'elastic-ui'
import { ArrowUpRight, BookOpen } from '@lucide/vue'
import { sourceIcon } from '../../lib/explore-icons.js'
import { safeHttpsUrl, sourceDate, sourceDomain, sourceProvider, sourceViaLabel } from '../../lib/explore-sources.js'

// The view's sources in the header's top-right corner: one icon and a count opening a popover
// with each source's title, domain, date and an https link to open it.
defineProps({ sources: { type: Array, default: () => [] } })
const { t } = useI18n()

const href = (source) => safeHttpsUrl(source?.url)
const meta = (source) =>
  [sourceDomain(source?.url), sourceDate(source), sourceProvider(source) ? sourceViaLabel(source) : '']
    .filter(Boolean)
    .join(' · ')
</script>

<template>
  <Popover v-if="sources.length">
    <PopoverTrigger as-child>
      <Button
        variant="ghost"
        size="sm"
        :icon="BookOpen"
        class="shrink-0"
        :aria-label="t('explore.sources.label', { n: sources.length })"
        :title="t('explore.sources.label', { n: sources.length })"
      >
        <span class="tabular-nums">{{ sources.length }}</span>
      </Button>
    </PopoverTrigger>
    <PopoverContent
      side="bottom"
      align="end"
      :side-offset="8"
      fluid
      :style="{ '--popover-width': '22rem' }"
    >
      <ul class="m-0 flex list-none flex-col gap-3 p-0">
        <li
          v-for="source in sources"
          :key="`${source.url}|${source.title}`"
          class="flex min-w-0 items-start gap-2"
        >
          <component
            :is="sourceIcon(source.kind)"
            class="mt-0.5 size-3.5 shrink-0 text-fg-muted"
            :stroke-width="1.6"
            aria-hidden="true"
          />
          <div class="flex min-w-0 flex-1 flex-col gap-0.5">
            <span class="min-w-0 truncate text-label text-fg">{{ source.title }}</span>
            <span v-if="source.credit" class="min-w-0 truncate text-meta text-fg-muted">{{ source.credit }}</span>
            <span v-if="meta(source)" class="min-w-0 truncate text-meta text-fg-muted">{{ meta(source) }}</span>
          </div>
          <a
            v-if="href(source)"
            :href="href(source)"
            target="_blank"
            rel="noopener noreferrer"
            class="mt-0.5 inline-flex size-6 shrink-0 items-center justify-center rounded-md text-fg-muted hover:bg-bg-muted hover:text-fg focus-ring"
            :aria-label="t('explore.sources.open', { title: source.title })"
            :title="t('explore.sources.open', { title: source.title })"
          >
            <ArrowUpRight class="size-3.5" aria-hidden="true" />
          </a>
        </li>
      </ul>
    </PopoverContent>
  </Popover>
</template>
