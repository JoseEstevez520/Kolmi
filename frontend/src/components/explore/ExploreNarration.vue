<script setup>
import { computed, inject, onBeforeUnmount, ref, unref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Button } from 'elastic-ui'
import { Pause, Play, Sparkles } from '@lucide/vue'
import { ALLOWED_IMAGES } from '../../lib/openui/context.js'
import { allowedImageUrl, safeHttpsUrl } from '../../lib/explore-sources.js'

// A generated illustration with its spoken narration. The text follows the voice word by word
// when the tool gave the timing of each word, and is just text when it did not. The picture and
// the voice come from the tool's own output; the app wrote their links, never the model.
const props = defineProps({ item: { type: Object, default: () => ({}) } })
const { t } = useI18n()
const allowed = inject(ALLOWED_IMAGES, null)

const image = computed(() => allowedImageUrl(props.item?.image, unref(allowed)))
const audio = computed(() => safeHttpsUrl(props.item?.audio))
const words = computed(() =>
  (Array.isArray(props.item?.words) ? props.item.words : [])
    .map((word) => ({ t: String(word?.t ?? ''), s: Number(word?.s), e: Number(word?.e) }))
    .filter((word) => word.t && Number.isFinite(word.s) && Number.isFinite(word.e)),
)

const player = ref(null)
const playing = ref(false)
const now = ref(0)
// The word being spoken: the last one that has started.
const current = computed(() => {
  if (!playing.value && now.value === 0) return -1
  let found = -1
  words.value.forEach((word, index) => {
    if (word.s <= now.value) found = index
  })
  return found
})

function toggle() {
  const el = player.value
  if (!el) return
  if (el.paused) el.play().catch(() => {})
  else el.pause()
}
const onTime = () => (now.value = player.value?.currentTime ?? 0)
const onEnd = () => {
  playing.value = false
  now.value = 0
}
onBeforeUnmount(() => player.value?.pause())
</script>

<template>
  <figure class="not-prose my-8 flex flex-col gap-3" data-explore-narration>
    <div v-if="image" class="relative overflow-hidden rounded-xl bg-bg-muted">
      <img
        :src="image"
        :alt="item.label || ''"
        class="aspect-video w-full object-cover"
        referrerpolicy="no-referrer"
        loading="lazy"
      />
      <Button
        v-if="audio"
        variant="ghost"
        size="sm"
        :icon="playing ? Pause : Play"
        class="absolute bottom-2 left-2 bg-bg"
        :aria-label="playing ? t('explore.narration.pause') : t('explore.narration.play')"
        :title="playing ? t('explore.narration.pause') : t('explore.narration.play')"
        @click="toggle"
      />
    </div>
    <Button
      v-else-if="audio"
      variant="ghost"
      size="sm"
      :icon="playing ? Pause : Play"
      class="self-start"
      :aria-label="playing ? t('explore.narration.pause') : t('explore.narration.play')"
      :title="playing ? t('explore.narration.pause') : t('explore.narration.play')"
      @click="toggle"
    />
    <audio
      v-if="audio"
      ref="player"
      :src="audio"
      preload="none"
      class="hidden"
      @play="playing = true"
      @pause="playing = false"
      @ended="onEnd"
      @timeupdate="onTime"
    />
    <p class="m-0 text-ui text-fg-muted">
      <template v-if="words.length">
        <span v-for="(word, index) in words" :key="index" :class="index <= current ? 'text-fg' : ''">{{ word.t }}{{ ' ' }}</span>
      </template>
      <template v-else>{{ item.text }}</template>
    </p>
    <figcaption v-if="item.credit" class="inline-flex items-center gap-1 text-meta text-fg-muted">
      <Sparkles class="size-3" :stroke-width="1.6" aria-hidden="true" />{{ item.credit }}
    </figcaption>
  </figure>
</template>
