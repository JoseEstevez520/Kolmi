<script setup>
import LandingSection from '../components/LandingSection.vue'
import RichParas from '../components/RichParas.vue'
import { useCopy } from '../i18n.js'

const props = defineProps({ locale: { type: String, required: true } })
const copy = useCopy(props.locale)

// "What is Kolmi?": the before and after first, as the README opens with it, then the problem
// and the idea in words. The scene (HiveScene) is an island, passed in the `scene` slot.
</script>

<template>
  <LandingSection id="what" :title="copy.what.title">
    <slot name="scene" />
    <RichParas :text="copy.what.body[0]" />
  </LandingSection>
</template>
