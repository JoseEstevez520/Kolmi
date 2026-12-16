<script setup>
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import {
  Button,
  DialogMorph,
  DialogMorphClose,
  DialogMorphTitle,
  Skeleton,
  Video,
} from 'elastic-ui'
import { Play } from '@lucide/vue'
import { formatDuration, formatSize, videoUrl } from '../lib/files.js'

// One video of a course, group or topic: a sunk-tone pill with a play icon and its duration,
// muted once it has been watched in this browser. Its dialog is the library's, playing the
// native video with a signed link that lasts long enough to watch.
const props = defineProps({
  video: { type: Object, required: true },
})
const { t } = useI18n()
const WATCHED_KEY = 'kolmi.videos.watched'

function readWatched() {
  try {
    const saved = JSON.parse(localStorage.getItem(WATCHED_KEY) || '[]')
    return new Set(Array.isArray(saved) ? saved : [])
  } catch {
    return new Set()
  }
}
const watched = ref(readWatched().has(props.video.file_id))
const open = ref(false)
const url = ref('')
const error = ref('')
const duration = computed(() => formatDuration(props.video.duration_seconds))
const name = computed(() => props.video.title || props.video.name || t('routes.video'))
const pillClass = computed(() => [
  'h-8 gap-1.5 rounded-full px-3 text-label font-medium',
  'bg-[color:var(--button-bg,var(--color-bg-inset))] text-[color:var(--button-fg,var(--color-fg))]',
  'hover:bg-[color:var(--button-bg-hover,var(--color-surface-sunk))]',
  watched.value && 'text-fg-muted hover:text-fg-muted',
])

function markWatched() {
  watched.value = true
  try {
    const saved = readWatched()
    saved.add(props.video.file_id)
    localStorage.setItem(WATCHED_KEY, JSON.stringify([...saved]))
  } catch {
    // Storage blocked: it just does not remember.
  }
}

async function load() {
  if (url.value) return
  error.value = ''
  try {
    url.value = await videoUrl(props.video.file_id)
  } catch (e) {
    error.value = e.message || t('files.videoError')
  }
}
watch(open, (isOpen) => isOpen && load())
watch(
  () => props.video.file_id,
  () => {
    watched.value = readWatched().has(props.video.file_id)
    url.value = ''
    error.value = ''
    if (open.value) load()
  },
)
</script>

<template>
  <DialogMorph
    v-model:open="open"
    variant="ghost"
    class="[--dialog-width:48rem]"
    :trigger-class="pillClass"
    trigger-radius="9999px"
  >
    <template #trigger>
      <Play class="size-3.5" aria-hidden="true" />
      <span>{{ duration || t('routes.video') }}</span>
      <span class="sr-only">{{ name }}</span>
    </template>
    <template #default="{ close }">
      <DialogMorphTitle>{{ name }}</DialogMorphTitle>
      <div class="mt-4">
        <Video
          v-if="url"
          :src="url"
          :label="name"
          :meta="formatSize(video.size)"
          @ended="markWatched"
        />
        <Skeleton v-else-if="!error" class="aspect-video w-full rounded-[var(--radius-lg)]" />
        <p v-else class="text-meta text-[color:var(--color-danger)]" role="alert">{{ error }}</p>
      </div>
      <div class="mt-4 flex justify-end">
        <DialogMorphClose as-child>
          <Button variant="ghost">{{ t('common.close') }}</Button>
        </DialogMorphClose>
      </div>
    </template>
  </DialogMorph>
</template>
