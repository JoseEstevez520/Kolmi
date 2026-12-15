<script setup>
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import { Button, StatusText, Textarea } from 'elastic-ui'
import { ArrowRight, Bot, Route as RouteIcon, Send } from '@lucide/vue'
import ConnectQuick from '../components/ConnectQuick.vue'
import NextSteps from '../components/NextSteps.vue'
import { connection, loadConnection } from '../lib/mcpConnection.js'
import PageCard from '../components/PageCard.vue'
import PageLayout from '../components/PageLayout.vue'
import { api } from '../lib/api.js'
import { invalidate } from '../lib/cached.js'
import { finishFirstRun } from '../lib/firstRun.js'
import { noteStatusLabel } from '../lib/format.js'

// A new student's first minutes: one step, the real one. They write a note and see it wait for the
// night's pass, so there is no counter to fill (one step of one is not progress). Then, optionally,
// they can connect their own AI in one click (or somewhere else, later), try Routes, and go on.
// Never required, never counted. Shown once; Skip ends it too.
const { t } = useI18n()
const router = useRouter()

const text = ref('')
const saving = ref(false)
const error = ref('')
const note = ref(null)

async function save() {
  const content = text.value.trim()
  if (!content || saving.value) return
  saving.value = true
  error.value = ''
  try {
    note.value = await api.createNote({ content })
    invalidate('notes')
  } catch (e) {
    error.value = e.message || t('common.somethingWrongLong')
  } finally {
    saving.value = false
  }
}

// Where the optional steps go: the AI's settings only when one click is not on offer here.
const suggestions = computed(() => [
  ...(connection.value && !connection.value.oauth ? [{ id: 'ai', icon: Bot, label: t('nextSteps.ai'), to: '/settings' }] : []),
  { id: 'routes', icon: RouteIcon, label: t('welcome.routes'), to: '/routes' },
])

onMounted(loadConnection)

async function leave(to = '/') {
  // Failing to record it only means it is offered again next time.
  await finishFirstRun().catch(() => {})
  router.replace(to)
}
</script>

<template>
  <main class="py-16">
    <PageLayout :title="t('welcome.title')">
      <div v-if="!note" class="not-prose flex flex-col gap-3">
        <Textarea
          v-model="text"
          rows="5"
          autofocus
          :aria-label="t('welcome.title')"
          :placeholder="t('welcome.placeholder')"
          @keydown.ctrl.enter.prevent="save"
          @keydown.meta.enter.prevent="save"
        />
        <StatusText v-if="error" :text="error" error />
        <div class="flex items-center gap-2">
          <Button :icon="Send" :loading="saving" :disabled="!text.trim()" @click="save">{{ t('welcome.send') }}</Button>
          <Button variant="ghost" @click="leave()">{{ t('welcome.skip') }}</Button>
        </div>
      </div>

      <div v-else class="not-prose flex flex-col gap-10">
        <div class="flex flex-col gap-3">
          <PageCard :description="note.content" :status="noteStatusLabel(note.status)" state="idle" clamp />
          <p class="text-label text-fg-secondary">{{ t('welcome.saved') }}</p>
        </div>

        <!-- Optional, and never counted: the note was the one step. -->
        <section v-show="connection?.oauth" class="flex flex-col gap-3">
          <h2 class="text-label font-medium text-fg">{{ t('welcome.connect') }}</h2>
          <ConnectQuick />
        </section>

        <div class="flex flex-wrap items-center gap-2">
          <Button :icon="ArrowRight" @click="leave()">{{ t('welcome.done') }}</Button>
          <NextSteps :items="suggestions" @pick="(item) => leave(item.to)" />
        </div>
      </div>
    </PageLayout>
  </main>
</template>
