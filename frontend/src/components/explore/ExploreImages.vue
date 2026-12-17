<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { GalleryItem } from 'elastic-ui'
import { ArrowUpRight } from '@lucide/vue'
import { normalizeImageUrl, safeHttpsUrl, sourceDomain } from '../../lib/explore-sources.js'

// Real images from the view's sources (Monid image tools or Wikimedia Commons). They arrive as
// their source does, so they never hold up the first content; each keeps its attribution and
// links back to its source page. An image already drawn inside the view is not repeated here.
const props = defineProps({
  sources: { type: Array, default: () => [] },
  source: { type: String, default: '' },
  // Images an earlier view of the session already showed.
  used: { type: Array, default: () => [] },
})
const { t } = useI18n()

const images = computed(() => {
  const seen = new Set(props.used.map((url) => normalizeImageUrl(url)))
  const out = []
  for (const source of props.sources || []) {
    const src = normalizeImageUrl(source?.image)
    if (!src || seen.has(src) || (props.source && props.source.includes(src))) continue
    seen.add(src)
    const domain = sourceDomain(source.url)
    out.push({
      // A chart or diagram (PNG or SVG) is shown whole; only a photo is cropped to the band.
      whole: /\.(png|svg)(\?|\/|$)/i.test(src),
      src,
      title: source.title || domain || props.t('explore.images.label'),
      alt: source.title || '',
      credit: source.credit || source.provider || '',
      domain,
      href: safeHttpsUrl(source.url),
    })
  }
  return out.slice(0, 4)
})
</script>

<template>
  <div v-if="images.length" class="explore-images mt-6 grid gap-4" :class="images.length > 1 && 'sm:grid-cols-2'">
    <div
      v-for="image in images"
      :key="image.src"
      class="flex min-w-0 flex-col gap-1.5"
      :class="image.whole && 'explore-whole'"
    >
      <GalleryItem :src="image.src" :alt="image.alt" zoom />
      <a
        v-if="image.href"
        :href="image.href"
        target="_blank"
        rel="noopener noreferrer"
        class="inline-flex w-fit max-w-full items-center gap-1 text-meta text-fg-muted hover:text-fg focus-ring"
        :aria-label="t('explore.sources.open', { title: image.title })"
        :title="t('explore.sources.open', { title: image.title })"
      >
        <span class="truncate">{{ image.credit || image.domain }}</span>
        <ArrowUpRight class="size-3 shrink-0" aria-hidden="true" />
      </a>
    </div>
  </div>
</template>

<style scoped>
/* A band across the column, never taller than a third of the screen. */
.explore-images :deep(figure img) {
  aspect-ratio: auto;
  height: clamp(10rem, 32dvh, 18rem);
  object-fit: cover;
}
.explore-images .explore-whole :deep(figure img) {
  object-fit: contain;
}
</style>
