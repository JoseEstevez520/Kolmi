<script setup>
import LandingSection from '../components/LandingSection.vue'
import RichParas from '../components/RichParas.vue'
import { useCopy } from '../i18n.js'

const props = defineProps({ locale: { type: String, required: true } })
const copy = useCopy(props.locale)

// "What is Kolmi?": the before and after, in the scene (HiveScene, an island passed in the `scene`
// slot), then what Kolmi does in two sentences. Not the problem (Jose didn't like that text).
</script>

<template>
  <LandingSection id="what" :title="copy.what.title">
    <slot name="scene" />
    <RichParas :text="copy.what.body[0]" />
  </LandingSection>
</template>
