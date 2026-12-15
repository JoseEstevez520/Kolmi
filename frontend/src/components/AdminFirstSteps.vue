<script setup>
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import {
  Button,
  CopyButton,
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
import { FolderTree, SkipForward, X } from '@lucide/vue'
import FlagIcon from './FlagIcon.vue'
import { api } from '../lib/api.js'
import {
  dismissFirstSteps,
  firstStepsVisible,
  loadFirstSteps,
  skipStep,
  state,
  steps,
} from '../lib/firstSteps.js'
import { inviteLink } from '../lib/invite.js'

// The admin's first steps on a new instance, on Home, kept light: the class language, the sections
// and the invite. Each ticks by itself when the instance says it is done (lib/firstSteps.js), can be
// skipped, and the whole list goes when nothing is left or it is dismissed. The sections step only
// opens the content admin: nothing is drafted for a class the app knows nothing about. The
// timetable is not a step; it is filled in later from its own page.
const { t, te } = useI18n()

const settings = ref(null)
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

      <!-- Sections -->
      <li v-if="!byId.structure.skipped || byId.structure.done" class="flex flex-col gap-2 py-3">
        <div class="flex min-h-9 items-center gap-3">
          <Status compact :state="byId.structure.done ? 'done' : 'idle'" :label="t('firstSteps.structure')" />
          <span :class="['min-w-0 flex-1 text-label', byId.structure.done ? 'text-fg-muted' : 'text-fg']">{{ t('firstSteps.structure') }}</span>
          <Button variant="ghost" size="icon" to="/admin/content" :aria-label="t('firstSteps.openContent')" :title="t('firstSteps.openContent')"><FolderTree /></Button>
          <Button v-if="!byId.structure.done" variant="ghost" size="icon" :aria-label="t('firstSteps.skip')" :title="t('firstSteps.skip')" @click="skipStep('structure')"><SkipForward /></Button>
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
