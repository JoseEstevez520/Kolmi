<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { NavTree, NavTreeGroup, NavTreeItem, Timetable } from 'elastic-ui'
import { usePreviewData } from '../../lib/previewData.js'

// build_class_structure: the sections and pages that would be added, and the week they would
// fill. The slots are green blocks over the timetable's own hours, drawn from the days of the
// class's timetable plus any the draft adds.
const props = defineProps({ args: { type: Object, default: () => ({}) } })
const { t, locale } = useI18n()
const data = usePreviewData()
data.ensure.schedule()

const sections = computed(() =>
  (props.args.sections ?? []).filter((s) => String(s?.title ?? '').trim()),
)
const slots = computed(() => (props.args.slots ?? []).filter((s) => s?.start_time && s?.end_time))

const settings = computed(() => data.schedule.value?.settings)
const days = computed(() =>
  [...new Set([...(settings.value?.schedule_days ?? []), ...slots.value.map((s) => s.day)])].sort((a, b) => a - b),
)
const dayNames = computed(() =>
  days.value.map((iso) => new Intl.DateTimeFormat(locale.value, { weekday: 'long' }).format(new Date(2026, 0, 4 + iso))),
)
const hours = computed(() => ({
  start: [settings.value?.schedule_start, ...slots.value.map((s) => s.start_time)].filter(Boolean).sort()[0],
  end: [settings.value?.schedule_end, ...slots.value.map((s) => s.end_time)].filter(Boolean).sort().at(-1),
}))
const blocks = computed(() =>
  slots.value.map((s, i) => ({
    id: i,
    day: days.value.indexOf(s.day),
    start: s.start_time,
    end: s.end_time,
    title: s.section,
    color: 'var(--color-success)',
  })),
)
</script>

<template>
  <div class="flex flex-col gap-4">
    <NavTree v-if="sections.length" static :label="t('chat.preview.toCreate')">
      <NavTreeGroup v-for="(section, i) in sections" :key="i" :label="section.title" default-open>
        <NavTreeItem v-for="(page, j) in section.pages ?? []" :key="j" :value="`${i}-${j}`" mark="new">
          {{ page.title }}
        </NavTreeItem>
      </NavTreeGroup>
    </NavTree>
    <Timetable
      v-if="blocks.length && settings"
      :days="dayNames"
      :start="hours.start"
      :end="hours.end"
      :events="blocks"
      :breaks="settings.schedule_breaks"
      :session-minutes="settings.schedule_session_minutes"
      still
    />
  </div>
</template>
