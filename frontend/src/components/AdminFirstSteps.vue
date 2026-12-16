<script setup>
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import {
  Button,
  CopyButton,
  Progress,
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
  Stat,
  Status,
  StatusText,
  Switch,
  TruncatedText,
} from 'elastic-ui'
import { Bot, CalendarDays, FolderTree, ImageDown, Route, SkipForward, X } from '@lucide/vue'
import FlagIcon from './FlagIcon.vue'
import NextSteps from './NextSteps.vue'
import { api } from '../lib/api.js'
import {
  allSettled,
  dismissFirstSteps,
  doneCount,
  firstStepsVisible,
  loadFirstSteps,
  skipStep,
  state,
  steps,
  total,
} from '../lib/firstSteps.js'
import { downloadInvitation } from '../lib/invitationImage.js'
import { inviteLink } from '../lib/invite.js'

// The admin's first steps on a new instance, on Home, kept light: the class language, the sections
// and the invite. The number and the bar count what is done, and only the next step is open. Each
// step's status ticks by itself when the instance says it is done (lib/firstSteps.js) and can be
// skipped. When none is left the card keeps only its suggestions (the timetable, the admin's own
// AI, Routes: none counted, all ignorable) until it is dismissed. The sections step only opens the
// content admin: nothing is drafted for a class the app knows nothing about.
const { t, te } = useI18n()

const settings = ref(null)
const saveError = ref('')
const imageError = ref('')
// A step the admin opened ahead of the next one.
const picked = ref('')

const byId = computed(() => Object.fromEntries(steps.value.map((s) => [s.id, s])))
const open = computed(() => steps.value.filter((s) => !s.done && !s.skipped))
const current = computed(() => open.value.find((s) => s.id === picked.value)?.id ?? open.value[0]?.id)
const link = computed(() => inviteLink(state.value?.class_code))
const languageName = ({ code, name }) => (te(`admin.classLanguage.names.${code}`) ? t(`admin.classLanguage.names.${code}`) : name)

const suggestions = computed(() => [
  { id: 'schedule', icon: CalendarDays, label: t('sidebar.schedule'), to: '/schedule' },
  { id: 'ai', icon: Bot, label: t('nextSteps.ai'), to: '/settings' },
  { id: 'routes', icon: Route, label: t('sidebar.routes'), to: '/routes' },
])

async function loadSettings() {
  try {
    settings.value = await api.settings()
  } catch {
    // The rows that need it stay out.
  }
}

async function saveSettings(patch) {
  saveError.value = ''
  const before = settings.value
  try {
    settings.value = await api.updateSettings(patch)
    await loadFirstSteps()
  } catch (e) {
    settings.value = before
    saveError.value = e.message || t('common.somethingWrongLong')
  }
}

async function makeImage() {
  imageError.value = ''
  try {
    await downloadInvitation({
      link: link.value,
      code: state.value.class_code,
      slogan: t('app.slogan'),
      codeLabel: t('register.classCode'),
    })
  } catch {
    imageError.value = t('firstSteps.imageError')
  }
}

onMounted(() => {
  loadFirstSteps()
  loadSettings()
})
</script>

<template>
  <section
    v-if="firstStepsVisible"
    :aria-label="t('firstSteps.title')"
    class="not-prose relative mb-10 rounded-2xl bg-bg-muted p-5 sm:p-8"
  >
    <Button
      variant="ghost"
      size="icon"
      class="absolute top-3 right-3 sm:top-5 sm:right-5"
      :aria-label="t('firstSteps.dismiss')"
      :title="t('firstSteps.dismiss')"
      @click="dismissFirstSteps"
    >
      <X />
    </Button>

    <div class="flex flex-col gap-6">
      <template v-if="!allSettled">
        <header class="flex flex-col gap-1 pr-12">
          <h2 class="m-0 text-meta font-normal text-fg-muted">{{ t('firstSteps.title') }}</h2>
          <Stat :value="`${doneCount}/${total}`" />
          <Progress :value="doneCount" :max="total" :aria-label="t('firstSteps.title')" />
        </header>

        <ul class="m-0 flex list-none flex-col gap-1 p-0">
          <template v-for="id in ['language', 'structure', 'invite']" :key="id">
            <li v-if="byId[id].done || !byId[id].skipped" class="flex flex-col gap-3">
              <!-- Done: small, ticked by the status ring. -->
              <div v-if="byId[id].done" class="flex min-h-10 items-center">
                <Status state="done" :label="t(`firstSteps.${id}`)" />
              </div>

              <!-- Not yet and not the next: small; it can be opened ahead. -->
              <button
                v-else-if="current !== id"
                type="button"
                class="flex min-h-10 w-full cursor-pointer items-center rounded-lg text-left"
                @click="picked = id"
              >
                <Status state="idle" :label="t(`firstSteps.${id}`)" />
              </button>

              <!-- The next one: large, with what it needs. -->
              <template v-else>
                <div class="flex min-h-10 items-center gap-3">
                  <Status compact state="idle" :label="t(`firstSteps.${id}`)" />
                  <h2 class="m-0 min-w-0 flex-1 text-title text-fg">{{ t(`firstSteps.${id}`) }}</h2>
                  <Button variant="ghost" size="icon" :aria-label="t('firstSteps.skip')" :title="t('firstSteps.skip')" @click="skipStep(id)"><SkipForward /></Button>
                </div>

                <Select
                  v-if="id === 'language' && settings"
                  class="w-full sm:w-64"
                  :model-value="settings.class_language"
                  @update:model-value="(code) => code !== settings.class_language && saveSettings({ classLanguage: code })"
                >
                  <SelectTrigger :aria-label="t('firstSteps.language')">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem v-for="option in settings.languages" :key="option.code" :value="option.code">
                      <span class="flex items-center gap-2.5"><FlagIcon :code="option.code" />{{ languageName(option) }}</span>
                    </SelectItem>
                  </SelectContent>
                </Select>

                <div v-if="id === 'structure'">
                  <Button to="/admin/content" :icon="FolderTree">{{ t('firstSteps.openContent') }}</Button>
                </div>

                <template v-if="id === 'invite' && link">
                  <div class="flex items-center gap-2 rounded-lg bg-bg-inset py-1 pr-1 pl-3">
                    <TruncatedText class="min-w-0 flex-1 text-meta text-fg-secondary">{{ link }}</TruncatedText>
                    <CopyButton :value="link" :label="t('firstSteps.copy')" :copied-label="t('firstSteps.copied')" />
                    <Button variant="ghost" size="icon" :aria-label="t('firstSteps.image')" :title="t('firstSteps.image')" @click="makeImage"><ImageDown /></Button>
                  </div>
                  <StatusText v-if="imageError" :text="imageError" error />
                  <Switch v-if="settings" :model-value="settings.signups_need_approval" @update:model-value="(on) => saveSettings({ signupsNeedApproval: on })">
                    {{ t('admin.signups.enabled') }}
                  </Switch>
                </template>
              </template>
            </li>
          </template>
        </ul>

        <NextSteps :items="suggestions" />
      </template>

      <!-- Everything counted is done or left: the card is just where to go next. -->
      <div v-else class="flex items-center gap-3 pr-12">
        <Status compact state="done" :label="t('firstSteps.done')" />
        <NextSteps :items="suggestions" />
      </div>
    </div>
    <StatusText v-if="saveError" :text="saveError" error class="mt-3" />
  </section>
</template>
