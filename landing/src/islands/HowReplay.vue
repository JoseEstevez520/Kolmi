<script setup>
import { LayoutTemplate, NotebookPen, ShieldCheck } from '@lucide/vue'
import { AgentReplay } from 'elastic-ui'
import { useCopy } from '../i18n.js'

// The replay of "How it works" as an island: it plays once in view and pauses when it leaves.
// AgentReplay brings its own aurora, the one that follows the work.
const props = defineProps({ locale: { type: String, required: true } })
const copy = useCopy(props.locale)

const ICONS = { gatekeeper: ShieldCheck, notes: NotebookPen, web: LayoutTemplate }

const events = copy.how.events.map((event) => (event.icon ? { ...event, icon: ICONS[event.icon] } : event))
</script>

<template>
  <AgentReplay :events="events" :intro="copy.how.intro" />
</template>
