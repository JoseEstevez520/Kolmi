<script setup>
import { Pause, Play } from '@lucide/vue'
import { Button } from 'elastic-ui'
import { onMounted, onUnmounted, ref } from 'vue'

defineProps({
  name: { type: String, required: true },
  caption: { type: String, required: true },
})

const video = ref(null)
const playing = ref(false)
let manuallyPaused = false
let observer
let motion
let inView = false

function syncPlayback() {
  const player = video.value
  if (inView && !motion.matches && !manuallyPaused) {
    player.play().catch(() => {})
  } else {
    player.pause()
  }
}

function togglePlayback() {
  const player = video.value
  manuallyPaused = !player.paused
  if (manuallyPaused) {
    player.pause()
  } else {
    player.play().catch(() => {})
  }
}

onMounted(() => {
  motion = window.matchMedia('(prefers-reduced-motion: reduce)')
  motion.addEventListener('change', syncPlayback)
  observer = new IntersectionObserver(([entry]) => {
    inView = entry.isIntersecting
    syncPlayback()
  }, { threshold: 0.2 })
  observer.observe(video.value)
})

onUnmounted(() => {
  observer?.disconnect()
  motion?.removeEventListener('change', syncPlayback)
})
</script>

<template>
  <figure>
    <video ref="video" class="block aspect-video w-full rounded-xl border border-border bg-white"
      width="960" height="540" :poster="'/explore-media/' + name + '.webp'"
      :aria-label="caption" preload="none" muted loop playsinline
      @play="playing = true" @pause="playing = false">
      <source :src="'/explore-media/' + name + '.webm'" type="video/webm" />
      <source :src="'/explore-media/' + name + '.mp4'" type="video/mp4" />
    </video>
    <figcaption class="mt-1 flex items-center justify-between gap-2 text-xs text-fg-muted">
      {{ caption }}
      <Button variant="ghost" size="sm" :icon="playing ? Pause : Play"
        :aria-label="(playing ? 'Pause clip. ' : 'Play clip. ') + caption" @click="togglePlayback" />
    </figcaption>
  </figure>
</template>
