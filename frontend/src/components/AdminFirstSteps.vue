<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import {
  Button,
  CopyButton,
  Input,
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
  Status,
  StatusText,
  Switch,
  TruncatedText,
} from 'elastic-ui'
import { ArrowRight, CalendarDays, FolderTree, SkipForward, X } from '@lucide/vue'
import ActionProposal from './ActionProposal.vue'
import FlagIcon from './FlagIcon.vue'
import { api } from '../lib/api.js'
import { withLocalState } from '../lib/chat.js'
import { loadNodes } from '../lib/content.js'
import {
  dismissFirstSteps,
  firstStepsVisible,
  loadFirstSteps,
  skipStep,
  state,
  steps,
} from '../lib/firstSteps.js'
import { inviteLink } from '../lib/invite.js'

// The admin's first steps on a new instance, on Home: the class language, the sections, the
// timetable and the invite. Each ticks by itself when the instance says it is done (lib/firstSteps.js),
// can be skipped, and the whole list goes when nothing is left or it is dismissed. The sections
// are drafted by the AI from one line about the class and shown as a proposal, the chat's own card,
// edited and confirmed before anything is created.
const { t, te } = useI18n()

const settings = ref(null)
const about = ref('')
const proposal = ref(null)
const askError = ref('')
const drafting = ref(false)
const saveError = ref('')

const byId = computed(() => Object.fromEntries(steps.value.map((s) => [s.id, s])))
const link = computed(() => inviteLink(state.value?.class_code))
const languageName = ({ code, name }) => (te(`admin.classLanguage.names.${code}`) ? t(`admin.classLanguage.names.${code}`) : name)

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

async function suggest() {
  const text = about.value.trim()
  if (!text) return
  askError.value = ''
  drafting.value = true
  try {
    proposal.value = withLocalState(await api.suggestStructure(text))
  } catch (e) {
    askError.value = e.message || t('common.somethingWrongLong')
  } finally {
    drafting.value = false
  }
}

// The draft was built: the tree and the timetable changed, so the tree and the steps are read again.
watch(
  () => proposal.value?.status,
  async (status) => {
    if (status !== 'done') return
    await Promise.all([loadNodes(true).catch(() => {}), loadFirstSteps(), loadSettings()])
    // The card stays long enough to be read as done, then makes room.
    setTimeout(() => (proposal.value = null), 2500)
  },
)
// A cancelled draft leaves the line free for another try.
watch(
  () => proposal.value?.status,
  (status) => status === 'cancelled' && (proposal.value = null),
)

onMounted(() => {
  loadFirstSteps()
  loadSettings()
})
</script>

<template>
  <section
    v-if="firstStepsVisible"
    :aria-label="t('firstSteps.title')"
    class="not-prose mb-10 flex flex-col gap-2 rounded-2xl bg-bg-muted p-4 sm:p-6"
  >
    <header class="flex items-center justify-between gap-3">
      <h2 class="m-0 text-heading text-fg">{{ t('firstSteps.title') }}</h2>
      <Button variant="ghost" size="icon" :aria-label="t('firstSteps.dismiss')" :title="t('firstSteps.dismiss')" @click="dismissFirstSteps">
        <X />
      </Button>
    </header>

    <ul class="m-0 flex list-none flex-col gap-1 p-0">
      <!-- Language -->
      <li v-if="!byId.language.skipped || byId.language.done" class="flex flex-col gap-2 py-3">
        <div class="flex min-h-9 items-center gap-3">
          <Status compact :state="byId.language.done ? 'done' : 'idle'" :label="t('firstSteps.language')" />
          <span :class="['min-w-0 flex-1 whitespace-nowrap text-label', byId.language.done ? 'text-fg-muted' : 'text-fg']">{{ t('firstSteps.language') }}</span>
          <Select v-if="settings" class="w-32 sm:w-44" :model-value="settings.class_language" @update:model-value="(code) => code !== settings.class_language && saveSettings({ classLanguage: code })">
            <SelectTrigger :aria-label="t('firstSteps.language')">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem v-for="option in settings.languages" :key="option.code" :value="option.code">
                <span class="flex items-center gap-2.5"><FlagIcon :code="option.code" />{{ languageName(option) }}</span>
              </SelectItem>
            </SelectContent>
          </Select>
          <Button v-if="!byId.language.done" variant="ghost" size="icon" :aria-label="t('firstSteps.skip')" :title="t('firstSteps.skip')" @click="skipStep('language')"><SkipForward /></Button>
        </div>
      </li>

      <!-- Sections, drafted by the AI -->
      <li v-if="!byId.structure.skipped || byId.structure.done" class="flex flex-col gap-2 py-3">
        <div class="flex min-h-9 items-center gap-3">
          <Status compact :state="byId.structure.done ? 'done' : 'idle'" :label="t('firstSteps.structure')" />
          <span :class="['min-w-0 flex-1 text-label', byId.structure.done ? 'text-fg-muted' : 'text-fg']">{{ t('firstSteps.structure') }}</span>
          <Button variant="ghost" size="icon" to="/admin/content" :aria-label="t('firstSteps.openContent')" :title="t('firstSteps.openContent')"><FolderTree /></Button>
          <Button v-if="!byId.structure.done" variant="ghost" size="icon" :aria-label="t('firstSteps.skip')" :title="t('firstSteps.skip')" @click="skipStep('structure')"><SkipForward /></Button>
        </div>
        <form v-if="!byId.structure.done && !proposal" class="flex items-center gap-2" @submit.prevent="suggest">
          <Input v-model="about" class="flex-1" :aria-label="t('firstSteps.about')" :placeholder="t('firstSteps.about')" maxlength="1500" :disabled="drafting" />
          <Button type="submit" variant="ghost" size="icon" :loading="drafting" :disabled="!about.trim()" :aria-label="t('firstSteps.draft')" :title="t('firstSteps.draft')"><ArrowRight /></Button>
        </form>
        <StatusText v-if="askError" :text="askError" error />
        <ActionProposal v-if="proposal" :proposal="proposal" />
      </li>

      <!-- Timetable -->
      <li v-if="!byId.schedule.skipped || byId.schedule.done" class="flex flex-col gap-2 py-3">
        <div class="flex min-h-9 items-center gap-3">
          <Status compact :state="byId.schedule.done ? 'done' : 'idle'" :label="t('firstSteps.schedule')" />
          <span :class="['min-w-0 flex-1 text-label', byId.schedule.done ? 'text-fg-muted' : 'text-fg']">{{ t('firstSteps.schedule') }}</span>
          <Button variant="ghost" size="icon" to="/schedule" :aria-label="t('firstSteps.openSchedule')" :title="t('firstSteps.openSchedule')"><CalendarDays /></Button>
          <Button v-if="!byId.schedule.done" variant="ghost" size="icon" :aria-label="t('firstSteps.skip')" :title="t('firstSteps.skip')" @click="skipStep('schedule')"><SkipForward /></Button>
        </div>
      </li>

      <!-- Invite -->
      <li v-if="!byId.invite.skipped || byId.invite.done" class="flex flex-col gap-2 py-3">
        <div class="flex min-h-9 items-center gap-3">
          <Status compact :state="byId.invite.done ? 'done' : 'idle'" :label="t('firstSteps.invite')" />
          <span :class="['min-w-0 flex-1 text-label', byId.invite.done ? 'text-fg-muted' : 'text-fg']">{{ t('firstSteps.invite') }}</span>
          <Button v-if="!byId.invite.done" variant="ghost" size="icon" :aria-label="t('firstSteps.skip')" :title="t('firstSteps.skip')" @click="skipStep('invite')"><SkipForward /></Button>
        </div>
        <div v-if="link" class="flex items-center gap-2 rounded-lg bg-bg-inset py-1 pr-1 pl-3">
          <TruncatedText class="min-w-0 flex-1 text-meta text-fg-secondary">{{ link }}</TruncatedText>
          <CopyButton :value="link" :label="t('firstSteps.copy')" :copied-label="t('firstSteps.copied')" />
        </div>
        <Switch v-if="settings" :model-value="settings.signups_need_approval" @update:model-value="(on) => saveSettings({ signupsNeedApproval: on })">
          {{ t('admin.signups.enabled') }}
        </Switch>
      </li>
    </ul>
    <StatusText v-if="saveError" :text="saveError" error />
  </section>
</template>
