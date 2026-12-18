<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { ArrowUpRight, ThumbsUp } from '@lucide/vue'
import { safeHttpsUrl } from '../../lib/explore-sources.js'

// What people said about the subject, in their own words: each quote as the tool returned it,
// who wrote it, where, and the link to the original. The server already checked every quote
// against the tool's output; this only draws them.
const props = defineProps({ item: { type: Object, default: () => ({}) } })
const { t } = useI18n()

const quotes = computed(() =>
  (Array.isArray(props.item?.said) ? props.item.said : [])
    .map((node) => node?.props ?? {})
    .filter((said) => said.text && said.who)
    .map((said) => ({
      text: String(said.text),
      who: String(said.who),
      where: said.where ? String(said.where) : '',
      score: said.score != null && Number.isFinite(Number(said.score)) ? Number(said.score) : null,
      href: safeHttpsUrl(said.href),
    })),
)
</script>

<template>
  <figure v-if="quotes.length" class="not-prose my-8 flex flex-col gap-3" data-explore-voices>
    <figcaption v-if="item.label" class="text-label text-fg">{{ item.label }}</figcaption>
    <ul class="m-0 flex list-none flex-col gap-2 p-0">
      <li v-for="(quote, index) in quotes" :key="index" class="flex gap-3 rounded-xl bg-bg-muted p-4">
        <div class="flex min-w-0 flex-1 flex-col gap-2">
          <p class="m-0 whitespace-pre-line text-ui text-fg">{{ quote.text }}</p>
          <p class="m-0 flex min-w-0 items-center gap-2 text-meta text-fg-muted">
            <span class="min-w-0 truncate">{{ quote.who }}</span>
            <span v-if="quote.where" class="min-w-0 truncate">· {{ quote.where }}</span>
            <span v-if="quote.score !== null" class="inline-flex shrink-0 items-center gap-1 tabular-nums">
              <ThumbsUp class="size-3" :stroke-width="1.6" aria-hidden="true" />{{ quote.score }}
            </span>
          </p>
        </div>
        <a
          v-if="quote.href"
          :href="quote.href"
          target="_blank"
          rel="noopener noreferrer"
          class="inline-flex size-6 shrink-0 items-center justify-center rounded-md text-fg-muted hover:text-fg focus-ring"
          :aria-label="t('explore.sources.open', { title: quote.who })"
          :title="t('explore.sources.open', { title: quote.who })"
        >
          <ArrowUpRight class="size-3.5" aria-hidden="true" />
        </a>
      </li>
    </ul>
    <figcaption v-if="item.caption" class="text-meta text-fg-muted">{{ item.caption }}</figcaption>
  </figure>
</template>
