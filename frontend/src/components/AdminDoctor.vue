<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Button, StatusText } from 'elastic-ui'
import { CircleCheck, CircleX, Info, TriangleAlert } from '@lucide/vue'
import AdminSetting from './AdminSetting.vue'
import { api } from '../lib/api.js'

// The instance's check, on demand: it asks the model one short question, so it doesn't run on load.
// Each line is a name and a mark; the reason shows only for what needs a look, in the backend's words.
const { t } = useI18n()

const checks = ref([])
const checking = ref(false)
const error = ref('')

const ICONS = { ok: CircleCheck, warn: TriangleAlert, fail: CircleX, info: Info }
const TONES = { ok: 'text-success', warn: 'text-warning', fail: 'text-danger', info: 'text-fg-muted' }

const rows = computed(() =>
  checks.value.map((c) => ({
    ...c,
    label: t(`admin.doctor.names.${c.name}`),
    word: t(`admin.doctor.status.${c.status}`),
    icon: ICONS[c.status] ?? Info,
    tone: TONES[c.status] ?? 'text-fg-muted',
    showDetail: c.status === 'warn' || c.status === 'fail',
  })),
)

async function run() {
  checking.value = true
  error.value = ''
  try {
    checks.value = await api.doctor()
  } catch (e) {
    error.value = e.message || t('admin.doctor.failed')
  } finally {
    checking.value = false
  }
}
</script>

<template>
  <AdminSetting :title="t('admin.doctor.title')" :description="t('admin.doctor.hint')">
    <Button variant="outline" :loading="checking" @click="run">{{ t('admin.doctor.run') }}</Button>
    <StatusText v-if="error" :text="error" error />

    <ul v-if="rows.length" class="m-0 flex w-full list-none flex-col gap-2 p-0">
      <li v-for="row in rows" :key="row.name" class="flex min-w-0 items-start gap-2 text-meta">
        <component :is="row.icon" :class="['mt-0.5 size-4 shrink-0', row.tone]" :aria-label="row.word" role="img" />
        <span class="min-w-0">
          <span class="text-fg">{{ row.label }}</span>
          <span v-if="row.showDetail" class="block text-fg-muted">{{ row.detail }}</span>
        </span>
      </li>
    </ul>
  </AdminSetting>
</template>
