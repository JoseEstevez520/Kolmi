<script setup>
import { onBeforeUnmount as onLeaveCourseLocale } from 'vue'
import { borrowLocale } from '../lib/i18n.js'
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { Button, Callout, Field, PopoverMorph, PopoverMorphItem, Status, Steps, StepsItem, Textarea } from 'elastic-ui'
import { ChevronDown, X } from '@lucide/vue'
import PageLayout from '../components/PageLayout.vue'
import { loadNodes, nodes } from '../lib/content.js'
import { createCourse, getCourseRun } from '../lib/routes.js'

onLeaveCourseLocale(borrowLocale('es'))

// Asking for a course: what the student writes goes to the agents as it is, and the four
// settings are optional; whatever is left empty, Kolmi decides. Once asked, the same screen
// follows the run: the settings the agents filled in turn honey, then the outline, the screens
// and the review, and the course opens when it is ready. `?run=` keeps the run across a reload.
const { t } = useI18n()
const route = useRoute()
const router = useRouter()

const text = ref('')
const chosen = ref({ subject: null, topic: null, session: null, focus: null })
const run = ref(null)
const error = ref('')
const sending = ref(false)

const SESSIONS = ['exam', 'review', 'from_scratch']
const FOCUSES = ['theory', 'balanced', 'practice']
const STAGES = ['config', 'plan', 'screens', 'review']

onMounted(() => loadNodes())
const subjects = computed(() => nodes.value.filter((n) => n.kind === 'section'))
const topics = computed(() => {
  const subject = subjects.value.find((s) => s.title === chosen.value.subject)
  const under = subject ? [subject] : subjects.value
  return under.flatMap((s) => s.children ?? []).map((n) => n.title)
})

const rows = computed(() => [
  { key: 'subject', options: subjects.value.map((s) => s.title) },
  { key: 'topic', options: topics.value },
  { key: 'session', options: SESSIONS },
  { key: 'focus', options: FOCUSES },
])
const GROUPS = { session: 'sessions', focus: 'focuses' }
const label = (key, value) => (GROUPS[key] ? t(`routes.new.${GROUPS[key]}.${value}`) : value)

// What a row shows: the student's choice, or, once the run has them, the agents' (in honey).
const shown = computed(() => run.value?.settings ?? chosen.value)
const filled = computed(() => new Set(run.value?.filled ?? []))
const locked = computed(() => Boolean(run.value) && run.value.status !== 'failed')

function choose(key, value) {
  chosen.value = { ...chosen.value, [key]: value }
  if (key === 'subject') chosen.value.topic = null
}

async function make() {
  sending.value = true
  error.value = ''
  try {
    const { run_id: id } = await createCourse({ request: text.value, settings: chosen.value })
    router.replace({ query: { run: id } })
    run.value = { id, status: 'running', stage: 'config', steps: [], filled: [], settings: null }
    follow(id)
  } catch (e) {
    error.value = e.message || t('routes.new.error')
  } finally {
    sending.value = false
  }
}

let timer = null
async function follow(id) {
  clearTimeout(timer)
  try {
    run.value = await getCourseRun(id)
  } catch (e) {
    error.value = e.message || t('routes.new.error')
    return
  }
  if (run.value.status === 'running') timer = setTimeout(() => follow(id), 1500)
}
onBeforeUnmount(() => clearTimeout(timer))

// The course is ready: open it at its first screen.
watch(
  () => run.value?.status,
  (status) => {
    if (status !== 'done' || !run.value.route_id) return
    const to = run.value.first_page_id ? `/routes/${run.value.route_id}/pages/${run.value.first_page_id}` : `/routes/${run.value.route_id}`
    setTimeout(() => router.push(to), 900)
  },
)

onMounted(async () => {
  const id = Number(route.query.run)
  if (id) return follow(id)
  // Back on the screen with a course still being made: follow that one.
  try {
    const running = await getCourseRun()
    router.replace({ query: { run: running.id } })
    follow(running.id)
  } catch {
    // None is being made.
  }
})

const stageAt = computed(() => {
  if (!run.value) return 0
  if (run.value.status === 'done') return STAGES.length - 1
  const at = STAGES.indexOf(run.value.stage)
  return at < 0 ? STAGES.length - 1 : at
})
const stageState = (i) => {
  if (run.value?.status === 'done' || i < stageAt.value) return 'done'
  if (i > stageAt.value) return 'idle'
  return run.value?.status === 'failed' ? 'error' : 'working'
}
const stepState = (s) => ({ done: 'done', failed: 'error', writing: 'working' })[s.status] || 'idle'

function retry() {
  run.value = null
  router.replace({ query: {} })
}
</script>

<template>
  <main class="py-16">
    <PageLayout :title="t('routes.new.title')">
      <Field :label="t('routes.new.notes')">
        <Textarea
          v-model="text"
          rows="5"
          maxlength="4000"
          :disabled="locked"
          :placeholder="t('routes.new.placeholder')"
        />
      </Field>

      <!-- Settings as a settings list: the name on the left, the value at the end, and the room
           for clearing it kept, so choosing one doesn't move the row. -->
      <div class="mt-6 grid gap-1">
        <div v-for="row in rows" :key="row.key" class="flex min-h-11 items-center gap-2">
          <span class="flex-1 text-fg-secondary">{{ t(`routes.new.rows.${row.key}`) }}</span>
          <PopoverMorph
            v-if="!locked"
            role="menu"
            variant="ghost"
            size="sm"
            align="end"
            shrink
            :label="t(`routes.new.rows.${row.key}`)"
          >
            <template #trigger>
              <!-- Left empty, a setting is Kolmi's to fill: only the select's own chevron says it
                   can be chosen. -->
              <span class="inline-flex items-center gap-1.5">
                <span class="sr-only">{{ t(`routes.new.rows.${row.key}`) }}</span>
                <span v-if="shown[row.key]" class="text-fg">{{ label(row.key, shown[row.key]) }}</span>
                <ChevronDown class="size-4 text-fg-muted" aria-hidden="true" />
              </span>
            </template>
            <PopoverMorphItem v-for="option in row.options" :key="option" @select="choose(row.key, option)">
              {{ label(row.key, option) }}
            </PopoverMorphItem>
          </PopoverMorph>
          <span v-else class="px-3 text-ui" :class="filled.has(row.key) ? 'text-[#EFA220]' : shown[row.key] ? 'text-fg' : 'text-fg-muted'">
            <template v-if="shown[row.key]">
              <span v-if="filled.has(row.key)" aria-hidden="true">✦ </span>{{ label(row.key, shown[row.key]) }}
            </template>
          </span>
          <Button
            v-if="!locked && chosen[row.key]"
            variant="ghost"
            size="icon"
            :aria-label="t('routes.new.clear')"
            :title="t('routes.new.clear')"
            @click="choose(row.key, null)"
          >
            <X class="size-4" aria-hidden="true" />
          </Button>
          <span v-else-if="!locked" class="size-10 flex-none" aria-hidden="true" />
        </div>
      </div>

      <Callout v-if="error" type="caution" class="mt-6" :title="t('routes.new.error')">{{ error }}</Callout>

      <Button v-if="!run" class="mt-8" :disabled="sending" @click="make">{{ t('routes.new.make') }}</Button>

      <template v-else>
        <Callout v-if="run.status === 'failed'" type="caution" class="mt-8" :title="t('routes.new.failed')">
          {{ run.error }}
          <template #actions>
            <Button variant="ghost" size="sm" @click="retry">{{ t('routes.retry') }}</Button>
          </template>
        </Callout>
        <Steps :model-value="stageAt" static class="mt-10">
          <StepsItem v-for="(stage, i) in STAGES" :key="stage">
            <template #title>
              <span class="flex items-center gap-2">
                {{ t(`routes.new.stages.${stage}`) }}
                <Status :state="stageState(i)" compact />
              </span>
            </template>
            <p v-if="stage === 'plan' && run.title" class="!mb-0 font-medium">{{ run.title }}</p>
            <ol v-if="stage === 'plan' && run.steps.length" class="!mt-1 grid gap-0.5 text-fg-secondary">
              <li v-for="(s, n) in run.steps" :key="n">{{ s.title }}</li>
            </ol>
            <ul v-if="stage === 'screens' && run.steps.length && stageAt >= 2" class="grid gap-1">
              <li v-for="(s, n) in run.steps" :key="n" class="flex items-center gap-2 text-fg-secondary">
                <Status :state="stepState(s)" compact />{{ s.title }}
              </li>
            </ul>
            <p v-if="stage === 'review' && run.status === 'done'" class="!mb-0 text-fg-secondary">
              {{ run.sent_back ? t('routes.new.sentBack', { n: run.sent_back }) : t('routes.new.allGood') }}
            </p>
          </StepsItem>
        </Steps>
      </template>
    </PageLayout>
  </main>
</template>
