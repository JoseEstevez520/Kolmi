<script setup>
import { Download, MessageSquare, Radio, ScrollText } from '@lucide/vue'
import { Card, CardDescription, CardHeader, CardTitle } from 'elastic-ui'
import LandingSection from '../components/LandingSection.vue'
import { useCopy } from '../i18n.js'

const props = defineProps({ locale: { type: String, required: true } })
const copy = useCopy(props.locale)

// What else is in the app, as small cards with their icon, so the section is scanned rather than
// read. The chat is one more of them (Jose, 2026-12-13: "una tarjeta de las otras"), last, as the
// one that weighs least. The icons follow the items' order in the locales, the chat's after them.
const ICONS = [Radio, Download, ScrollText]
const cards = [...copy.today.items.map((item, i) => ({ ...item, icon: ICONS[i] })), { ...copy.today.chat, icon: MessageSquare }]
</script>

<template>
  <LandingSection id="today" :title="copy.today.title">
    <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <Card v-for="card in cards" :key="card.title" size="sm">
        <CardHeader class="gap-3">
          <component :is="card.icon" class="size-5 text-fg-secondary" :stroke-width="1.5" aria-hidden="true" />
          <div class="flex flex-col gap-1">
            <CardTitle size="sm">{{ card.title }}</CardTitle>
            <CardDescription>{{ card.text }}</CardDescription>
          </div>
        </CardHeader>
      </Card>
    </div>
  </LandingSection>
</template>
