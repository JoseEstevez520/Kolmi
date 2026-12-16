<script setup>
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import {
  Button,
  DialogMorph,
  DialogMorphClose,
  DialogMorphTitle,
  Field,
  FileUpload,
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from 'elastic-ui'
import { Trash2, Video } from '@lucide/vue'
import { api } from '../lib/api.js'
import {
  formatDuration,
  formatSize,
  MAX_FILE_BYTES,
  VIDEO_ACCEPT,
  videoDuration,
} from '../lib/files.js'

// Admin placement for a course's videos: pick the course, then the node they belong to (the
// whole course, a group or a topic), and upload or remove its videos. The file goes through the
// files bucket and files table like any upload; `add_route_video` places it on the node, in order.
const { t } = useI18n()
const open = ref(false)
const routes = ref([])
const routeId = ref('')
const nodeId = ref('')
const course = ref(null)
const rows = ref([])
const error = ref('')
const busy = ref(false)

const nodeOptions = computed(() => {
  if (!course.value) return []
  const out = [{ id: course.value.id, label: t('routes.videos.courseNode', { title: course.value.title }) }]
  for (const group of course.value.groups || []) {
    out.push({ id: group.id, label: t('routes.videos.groupNode', { title: group.title }) })
  }
  for (const topic of course.value.topics || []) {
    out.push({ id: topic.id, label: t('routes.videos.topicNode', { title: topic.title }) })
  }
  return out
})

const videos = computed(() => {
  if (!course.value || !nodeId.value) return []
  return course.value.videos?.[String(nodeId.value)] || course.value.videos?.[nodeId.value] || []
})

async function loadRoutes() {
  error.value = ''
  try {
    routes.value = (await api.listRoutes()).routes
    if (!routeId.value && routes.value.length) routeId.value = String(routes.value[0].id)
  } catch (e) {
    error.value = e.message || t('routes.videos.loadError')
  }
}

async function loadCourse() {
  error.value = ''
  course.value = null
  if (!routeId.value) return
  try {
    course.value = await api.getRoute(routeId.value)
    const found = nodeOptions.value.find((item) => String(item.id) === String(nodeId.value))
    if (!found) nodeId.value = String(nodeOptions.value[0]?.id ?? '')
  } catch (e) {
    error.value = e.message || t('routes.videos.loadError')
  }
}

watch(routeId, () => {
  nodeId.value = ''
  loadCourse()
})
watch(open, (isOpen) => {
  if (!isOpen) return
  if (!routes.value.length) loadRoutes()
  else if (routeId.value && !course.value) loadCourse()
})

async function upload(file, onProgress) {
  if (!nodeId.value) return
  error.value = ''
  const target = Number(nodeId.value)
  const duration = await videoDuration(file)
  const saved = await api.uploadFile({ file, nodeId: target, onProgress })
  try {
    await api.addRouteVideo({ nodeId: target, fileId: saved.id, durationSeconds: duration })
    rows.value = []
    await loadCourse()
  } catch (e) {
    await api.deleteFile(saved.id).catch(() => {})
    error.value = e.message || t('routes.videos.uploadError')
    throw e
  }
}

async function remove(video) {
  error.value = ''
  busy.value = true
  try {
    await api.deleteFile(video.file_id)
    await loadCourse()
  } catch (e) {
    error.value = e.message || t('routes.videos.removeError')
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <DialogMorph v-model:open="open" variant="ghost" size="icon" class="[--dialog-width:34rem]">
    <template #trigger>
      <Video class="size-4" aria-hidden="true" />
      <span class="sr-only">{{ t('routes.videos.title') }}</span>
    </template>
    <template #default="{ close }">
      <DialogMorphTitle>{{ t('routes.videos.title') }}</DialogMorphTitle>
      <div class="mt-4 flex flex-col gap-4">
        <Field :label="t('routes.videos.course')">
          <Select v-model="routeId">
            <SelectTrigger :aria-label="t('routes.videos.course')">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem v-for="item in routes" :key="item.id" :value="String(item.id)">
                {{ item.title }}
              </SelectItem>
            </SelectContent>
          </Select>
        </Field>

        <Field :label="t('routes.videos.node')">
          <Select v-model="nodeId" :disabled="!nodeOptions.length">
            <SelectTrigger :aria-label="t('routes.videos.node')">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem v-for="item in nodeOptions" :key="item.id" :value="String(item.id)">
                {{ item.label }}
              </SelectItem>
            </SelectContent>
          </Select>
        </Field>

        <ul v-if="videos.length" class="flex flex-col gap-1">
          <li v-for="video in videos" :key="video.id" class="flex items-center gap-2 rounded-lg bg-bg-muted px-3 py-2">
            <span class="min-w-0 flex-1 truncate text-label text-fg">{{ video.title || video.name }}</span>
            <span v-if="formatDuration(video.duration_seconds)" class="shrink-0 text-meta text-fg-muted">
              {{ formatDuration(video.duration_seconds) }}
            </span>
            <span class="shrink-0 text-meta text-fg-muted">{{ formatSize(video.size) }}</span>
            <Button
              variant="ghost"
              size="icon"
              :icon="Trash2"
              :disabled="busy"
              :aria-label="t('routes.videos.remove', { name: video.title || video.name })"
              :title="t('routes.videos.remove', { name: video.title || video.name })"
              @click="remove(video)"
            />
          </li>
        </ul>

        <Field :label="t('routes.videos.upload')" :description="t('routes.videos.hint')">
          <FileUpload
            v-model="rows"
            compact
            :multiple="false"
            :accept="VIDEO_ACCEPT"
            :max-size="MAX_FILE_BYTES"
            :upload="upload"
            :disabled="!nodeId"
          />
        </Field>

        <p v-if="error" class="text-meta text-[color:var(--color-danger)]" role="alert">{{ error }}</p>

        <div class="flex justify-end">
          <DialogMorphClose as-child>
            <Button variant="ghost">{{ t('common.close') }}</Button>
          </DialogMorphClose>
        </div>
      </div>
    </template>
  </DialogMorph>
</template>
