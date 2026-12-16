<script setup>
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { Card, CardDescription, CardHeader, CardTitle, FileIcon, Video } from 'elastic-ui'
import CardGrid from './CardGrid.vue'
import { downloadFile, formatSize, kindOf, videoUrl } from '../lib/files.js'

// The page's files, at its end: videos first, played inline, then the downloads drawn as cards.
// Both come from the page's own list, never written by the AI, so a file is never missing because
// a model forgot it. Nothing shows without files.
const props = defineProps({
  files: { type: Array, default: () => [] },
})
const { t } = useI18n()
const error = ref('')
const videos = computed(() => props.files.filter((file) => kindOf(file.name) === 'video'))
const downloads = computed(() => props.files.filter((file) => kindOf(file.name) !== 'video'))
const videoUrls = ref({})
const videoErrors = ref({})

async function loadVideo(video) {
  try {
    const url = await videoUrl(video.id)
    videoUrls.value = { ...videoUrls.value, [video.id]: url }
  } catch (e) {
    videoErrors.value = { ...videoErrors.value, [video.id]: e.message || t('files.videoError') }
  }
}

watch(
  () => videos.value.map((video) => video.id).join(','),
  () => {
    for (const video of videos.value) {
      if (!(video.id in videoUrls.value) && !(video.id in videoErrors.value)) loadVideo(video)
    }
  },
  { immediate: true },
)

async function open(file) {
  error.value = ''
  try {
    await downloadFile(file.id)
  } catch (e) {
    error.value = e.message || t('files.downloadError')
  }
}
</script>

<template>
  <section v-if="videos.length || downloads.length" class="not-prose mt-16 flex flex-col gap-8">
    <div v-if="videos.length" class="flex flex-col gap-3">
      <h2 class="text-meta font-normal text-fg-muted">{{ t('files.videos') }}</h2>
      <div class="flex flex-col gap-6">
        <template v-for="video in videos" :key="video.id">
          <Video
            v-if="videoUrls[video.id]"
            :src="videoUrls[video.id]"
            :title="video.name"
            :meta="formatSize(video.size)"
          />
          <p v-else-if="videoErrors[video.id]" class="text-meta text-[color:var(--color-danger)]" role="alert">
            {{ videoErrors[video.id] }}
          </p>
        </template>
      </div>
    </div>

    <div v-if="downloads.length" class="flex flex-col gap-3">
      <h2 class="text-meta font-normal text-fg-muted">{{ t('files.downloads') }}</h2>
      <CardGrid>
        <Card v-for="file in downloads" :key="file.id" href="#" size="sm" @click.prevent="open(file)">
          <CardHeader class="flex-row items-center gap-3">
            <FileIcon :name="file.name" />
            <div class="flex min-w-0 flex-col gap-0.5">
              <CardTitle size="sm" class="truncate">{{ file.name }}</CardTitle>
              <CardDescription>{{ formatSize(file.size) }}</CardDescription>
            </div>
          </CardHeader>
        </Card>
      </CardGrid>
    </div>

    <p v-if="error" class="text-meta text-[color:var(--color-danger)]" role="alert">{{ error }}</p>
  </section>
</template>
