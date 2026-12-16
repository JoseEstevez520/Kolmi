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
import { profile, session } from '../lib/auth.js'
import { formatDuration, formatSize, videoUrl } from '../lib/files.js'
import { markVideoWatched, readVideoWatched } from '../lib/watched.js'

// One video of a course, group or topic: a sunk-tone icon circle whose title and duration appear
// in its tooltip on hover and focus, muted once watched in this browser. Its dialog is the
// library's, playing the native video with a signed link that lasts long enough to watch.
const props = defineProps({
  video: { type: Object, required: true },
})
const { t } = useI18n()
const userId = computed(() => profile.value?.id || session.value?.user?.id || '')
const watched = ref(readVideoWatched(userId.value).has(props.video.file_id))
const open = ref(false)
const url = ref('')
const error = ref('')
const duration = computed(() => formatDuration(props.video.duration_seconds))
const name = computed(() => props.video.title || props.video.name || t('routes.video'))
const label = computed(() => (duration.value ? `${name.value} · ${duration.value}` : name.value))
const pillClass = computed(() => [
  'size-8 rounded-full p-0',
  'bg-[color:var(--button-bg,var(--color-bg-inset))]',
  'hover:bg-[color:var(--button-bg-hover,var(--color-surface-sunk))]',
  watched.value
    ? 'text-fg-muted hover:text-fg-secondary'
    : 'text-[color:var(--button-fg,var(--color-fg))] hover:text-fg',
])

function markWatched() {
  watched.value = true
  markVideoWatched(userId.value, props.video.file_id)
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
watch([() => props.video.file_id, userId], () => {
  watched.value = readVideoWatched(userId.value).has(props.video.file_id)
  url.value = ''
  error.value = ''
  if (open.value) load()
})
</script>

<template>
  <DialogMorph
    v-model:open="open"
    variant="ghost"
    size="icon"
    class="[--dialog-width:48rem]"
    :trigger-class="pillClass"
    :trigger-label="label"
    trigger-radius="9999px"
  >
    <template #trigger>
      <Play class="size-3.5 translate-x-[0.5px]" aria-hidden="true" />
    </template>
    <template #default>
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
