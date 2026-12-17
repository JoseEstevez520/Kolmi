<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import {
  Button,
  DialogMorph,
  DialogMorphClose,
  DialogMorphTitle,
  Field,
  FileUpload,
  Markdown,
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
  Status,
  Video as VideoPlayer,
} from 'elastic-ui'
import { Check, Clapperboard, MapPin, Trash2, Video } from '@lucide/vue'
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
// From the same node an admin can make a lesson video instead (`plan_educational_video`), confirm
// its beats (`render_educational_video`), follow the render (`get_video_job`) and place the
// finished MP4 on the node (`publish_educational_video`).
const { t } = useI18n()
const open = ref(false)
const routes = ref([])
const routeId = ref('')
const nodeId = ref('')
const course = ref(null)
const rows = ref([])
const error = ref('')
const busy = ref(false)

const POLL_MS = 3000
const job = ref(null)
const narrations = ref([])
const planning = ref(false)
const rendering = ref(false)
const publishing = ref(false)
let pollTimer = null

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

const beats = computed(() => narrations.value.map((line) => `- ${line}`).join('\n'))

const statusState = computed(() => {
  if (job.value?.status === 'done') return 'done'
  if (job.value?.status === 'failed') return 'error'
  return 'working'
})

const stageLabel = computed(() => {
  const stages = ['plan', 'queued', 'layout', 'voice', 'render', 'check', 'upload', 'done', 'failed']
  const stage = job.value?.status === 'failed' ? 'failed' : job.value?.stage
  const key = stages.includes(stage) ? stage : job.value?.status === 'done' ? 'done' : 'queued'
  return t(`routes.videos.stages.${key}`)
})

const doneMeta = computed(() => {
  const duration = formatDuration(job.value?.duration_seconds)
  const size = job.value?.size_bytes ? formatSize(job.value.size_bytes) : ''
  return [duration, size].filter(Boolean).join(' · ')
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

function stopPolling() {
  clearTimeout(pollTimer)
  pollTimer = null
}

function resetVideo() {
  stopPolling()
  job.value = null
  narrations.value = []
  planning.value = false
  rendering.value = false
  publishing.value = false
}

async function follow() {
  stopPolling()
  const id = job.value?.id
  if (id == null) return
  try {
    const seen = await api.getVideoJob(id)
    if (job.value?.id !== id) return
    job.value = seen
  } catch (e) {
    error.value = e.message || t('routes.videos.jobError')
    return
  }
  if (job.value.status === 'queued' || job.value.status === 'rendering') {
    pollTimer = setTimeout(follow, POLL_MS)
  }
}

async function makeVideo() {
  if (!nodeId.value || planning.value) return
  error.value = ''
  planning.value = true
  try {
    const planned = await api.planEducationalVideo({ nodeId: Number(nodeId.value) })
    job.value = planned
    narrations.value = planned.narrations || []
  } catch (e) {
    error.value = e.message || t('routes.videos.planError')
  } finally {
    planning.value = false
  }
}

async function renderVideo() {
  if (!job.value || rendering.value) return
  error.value = ''
  rendering.value = true
  try {
    job.value = await api.renderEducationalVideo(job.value.id)
    follow()
  } catch (e) {
    error.value = e.message || t('routes.videos.renderError')
  } finally {
    rendering.value = false
  }
}

async function publishVideo() {
  if (!job.value || publishing.value || !nodeId.value) return
  error.value = ''
  publishing.value = true
  try {
    await api.publishEducationalVideo({ jobId: job.value.id, nodeId: Number(nodeId.value) })
    resetVideo()
    await loadCourse()
  } catch (e) {
    error.value = e.message || t('routes.videos.publishError')
    publishing.value = false
  }
}

onBeforeUnmount(stopPolling)

watch(routeId, () => {
  nodeId.value = ''
  resetVideo()
  loadCourse()
})
watch(nodeId, resetVideo)
watch(open, (isOpen) => {
  if (!isOpen) {
    resetVideo()
    return
  }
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

        <div v-if="nodeId" class="flex flex-col gap-3">
          <div v-if="!job" class="flex items-center gap-2">
            <Button
              variant="ghost"
              size="icon"
              :icon="Clapperboard"
              :loading="planning"
              :disabled="planning"
              :aria-label="t('routes.videos.make')"
              :title="t('routes.videos.make')"
              @click="makeVideo"
            />
            <Status v-if="planning" state="working" :label="t('routes.videos.stages.plan')" />
          </div>

          <template v-else-if="job.status === 'planned'">
            <div v-if="beats" class="rounded-lg bg-bg-muted px-3 py-2">
              <Markdown :source="beats" />
            </div>
            <div class="flex items-center gap-2">
              <Button
                variant="ghost"
                size="icon"
                :icon="Check"
                :loading="rendering"
                :disabled="rendering"
                :aria-label="t('routes.videos.render')"
                :title="t('routes.videos.render')"
                @click="renderVideo"
              />
            </div>
          </template>

          <template v-else>
            <Status :state="statusState" :label="stageLabel" :reason="job.error || undefined" />
            <p
              v-if="job.status === 'failed' && job.error"
              class="text-meta text-[color:var(--color-danger)]"
              role="alert"
            >
              {{ job.error }}
            </p>
            <template v-if="job.status === 'done'">
              <VideoPlayer
                v-if="job.url"
                :src="job.url"
                :poster="job.contact_sheet_url || undefined"
                :title="job.title || t('routes.videos.title')"
                :meta="doneMeta"
              />
              <div class="flex items-center gap-2">
                <Button
                  variant="ghost"
                  size="icon"
                  :icon="MapPin"
                  :loading="publishing"
                  :disabled="publishing"
                  :aria-label="t('routes.videos.publish')"
                  :title="t('routes.videos.publish')"
                  @click="publishVideo"
                />
              </div>
            </template>
          </template>
        </div>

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
