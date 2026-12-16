<script setup>
import { onBeforeUnmount as onLeaveCourseLocale } from 'vue'
import { borrowLocale } from '../lib/i18n.js'
import { computed, onMounted, ref } from 'vue'
import { useRoute, RouterLink } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { Button, Callout, TooltipGroup } from 'elastic-ui'
import { Check, ChevronRight, Lock, Trophy } from '@lucide/vue'
import PageLayout from '../components/PageLayout.vue'
import VideoPill from '../components/VideoPill.vue'
import { routeCrumb } from '../lib/crumb.js'
import { getRoute } from '../lib/routes.js'
import { topicLook } from '../routes-content/spring-boot/topics.js'
import '../components/routes/routes.css'

// The course is in Spanish: the interface around it speaks Spanish too, without saving that choice.
onLeaveCourseLocale(borrowLocale('es'))

// One Route: its topics in order, each with its theory and practice page and whether each is
// locked, open or done. A locked page says what it waits for. Extra topics come after the path,
// apart from it and from its progress.
const { t } = useI18n()
const route = useRoute()
const data = ref(null)
const error = ref('')
const hint = ref(route.query.locked ? t('routes.reader.locked') : '')

async function load() {
  error.value = ''
  try {
    data.value = await getRoute(route.params.id)
    routeCrumb.value = { id: data.value.id, title: data.value.title }
  } catch (e) {
    error.value = e.message || t('routes.error')
  }
}
onMounted(load)

const pathTopics = computed(() => (data.value?.topics || []).filter((topic) => !topic.extra))
const allPages = computed(() => pathTopics.value.flatMap((topic) => topic.pages))
const done = computed(() => allPages.value.filter((p) => p.state === 'done').length)

// The topics with a heading where a new group starts, and that group's node id for its videos.
function withHeadings(topics) {
  let last = null
  return topics.map((topic) => {
    const heading = topic.group && topic.group !== last ? topic.group : null
    if (topic.group) last = topic.group
    return { topic, heading, groupId: topic.group_id, look: topicLook(topic.pages[0]?.key) }
  })
}

const videosOf = (nodeId) => {
  if (!data.value || nodeId == null) return []
  return data.value.videos?.[String(nodeId)] || data.value.videos?.[nodeId] || []
}
const courseVideos = computed(() => videosOf(data.value?.id))
const sections = computed(() => {
  const extras = (data.value?.topics || []).filter((topic) => topic.extra)
  const out = [{ title: null, rows: withHeadings(pathTopics.value) }]
  if (extras.length) out.push({ title: t('routes.extras'), rows: withHeadings(extras) })
  return out
})

function why(page) {
  const at = allPages.value.findIndex((p) => p.id === page.id)
  const before = allPages.value[at - 1]
  hint.value = before ? t('routes.lockedBy', { page: before.title }) : ''
}
</script>

<template>
  <main class="py-16">
    <PageLayout :title="data?.title || t('routes.title')" :lead="data?.description">
      <Callout v-if="error" type="caution" :title="t('routes.error')">
        {{ error }}
        <template #actions>
          <Button variant="ghost" size="sm" @click="load">{{ t('routes.retry') }}</Button>
        </template>
      </Callout>
      <TooltipGroup v-else-if="data">
        <div class="not-prose mb-8">
          <div class="flex gap-1" aria-hidden="true">
            <span v-for="p in allPages" :key="p.id" class="h-2 flex-1 rounded-full" :class="p.state === 'done' ? 'bg-[#efa220]' : 'bg-bg-inset'" />
          </div>
          <div class="mt-2 flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
            <span class="text-label text-fg-muted">{{ t('routes.pagesDone', { done, total: allPages.length }) }}</span>
            <RouterLink :to="`/routes/${data.id}/leaderboard`" class="inline-flex items-center gap-1.5 text-label text-fg-secondary hover:text-fg">
              <Trophy class="size-4 text-[#efa220]" aria-hidden="true" />{{ t('routes.leaderboard') }}
            </RouterLink>
          </div>
        </div>
        <div v-if="courseVideos.length" class="not-prose mb-6 flex flex-wrap gap-2">
          <VideoPill v-for="video in courseVideos" :key="video.id" :video="video" />
        </div>
        <p v-if="hint" class="not-prose mb-4 rounded-lg bg-bg-muted px-4 py-2 text-label text-fg-secondary" role="status">{{ hint }}</p>

        <section v-for="section in sections" :key="section.title || 'path'" :class="section.title ? 'mt-16 border-t border-border pt-2' : ''">
          <h2 v-if="section.title">{{ section.title }}</h2>
          <template v-for="{ topic, heading, groupId, look } in section.rows" :key="topic.id">
            <div v-if="heading" class="mt-10 mb-3 flex flex-wrap items-center justify-between gap-3">
              <h2 class="!m-0 text-label font-medium text-fg-muted">{{ heading }}</h2>
              <div v-if="videosOf(groupId).length" class="flex flex-wrap gap-2">
                <VideoPill v-for="video in videosOf(groupId)" :key="video.id" :video="video" />
              </div>
            </div>
            <div class="not-prose mb-2 flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-bg-muted px-3.5 py-3">
              <span v-if="look" :class="`rt-${look.color}`" class="rt-ink grid size-11 flex-none place-items-center">
                <component :is="look.icon" class="size-7" aria-hidden="true" />
              </span>
              <div class="min-w-0 flex-1">
                <div class="font-medium text-fg">{{ topic.title }}</div>
                <div v-if="topic.description" class="text-label text-fg-secondary">{{ topic.description }}</div>
              </div>
              <div class="flex flex-wrap gap-2">
                <VideoPill v-for="video in videosOf(topic.id)" :key="video.id" :video="video" />
                <component
                  :is="page.state === 'locked' ? 'button' : RouterLink"
                  v-for="page in topic.pages"
                  :key="page.id"
                  :to="page.state === 'locked' ? undefined : `/routes/${data.id}/pages/${page.id}`"
                  :type="page.state === 'locked' ? 'button' : undefined"
                  class="inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 text-label font-medium transition-colors"
                  :class="{
                    'bg-bg text-fg ring-2 ring-inset ring-[#efa220] hover:bg-bg-inset': page.state === 'open',
                    'bg-success/15 text-success hover:bg-success/25': page.state === 'done',
                    'cursor-not-allowed text-fg-muted ring-1 ring-inset ring-border': page.state === 'locked',
                  }"
                  :aria-label="`${t(`routes.${page.kind}`)}: ${t(`routes.states.${page.state}`)}`"
                  @click="page.state === 'locked' && why(page)"
                >
                  <Check v-if="page.state === 'done'" class="size-3.5 text-success" aria-hidden="true" />
                  <ChevronRight v-else-if="page.state === 'open'" class="size-3.5" aria-hidden="true" />
                  <Lock v-else class="size-3.5" aria-hidden="true" />
                  {{ t(`routes.${page.kind}`) }}
                </component>
              </div>
            </div>
          </template>
        </section>
      </TooltipGroup>
    </PageLayout>
  </main>
</template>
