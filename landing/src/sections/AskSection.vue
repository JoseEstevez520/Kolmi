<script setup>
import LandingSection from '../components/LandingSection.vue'
import RichParas from '../components/RichParas.vue'
import { useCopy } from '../i18n.js'

// The chat sits in the `chat` slot (an island: its card works). The text is plain HTML.
const props = defineProps({ locale: { type: String, required: true } })
const copy = useCopy(props.locale)
</script>

<template>
  <LandingSection id="chat" :title="copy.ask.title">
    <!-- The conversation on the left this time, to break the run of text-left sections, and drawn
         as a chat: over the same aurora as the replay in "How it works" (Jose, 2026-11-23). On a
         phone the text comes first. -->
    <div class="grid items-center gap-8 lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)] lg:gap-12">
      <slot name="chat" />
      <RichParas class="order-1 lg:order-2" :text="copy.ask.body" />
    </div>
  </LandingSection>
</template>
