<script setup>
import LandingSection from '../components/LandingSection.vue'
import RichParas from '../components/RichParas.vue'
import { useCopy } from '../i18n.js'

const props = defineProps({ locale: { type: String, required: true } })
const copy = useCopy(props.locale)

// Notes to a course: a sentence on what it is, then the video (studio profile `demos`,
// `kolmi-curso`). The video is made, not recorded: five notes become a route of topics, one
// topic's theory builds step by step, and two of its exercises are the course's own. Muted,
// looping, inline, like the git video above it. It sits after "the AI in a note" because it is
// the same idea one size up: from a note to a whole course.
</script>

<template>
  <LandingSection id="courses" :title="copy.courses.title">
    <!-- The video on the left, the text on the right: the opposite of the section above. -->
    <div class="grid items-center gap-8 lg:grid-cols-[minmax(0,7fr)_minmax(0,5fr)] lg:gap-12">
      <RichParas :text="copy.courses.body" class="lg:order-2" />
      <figure class="m-0 lg:order-1">
        <video
          class="block w-full rounded-[1.8rem] bg-white"
          src="/video/courses.mp4"
          poster="/video/courses.jpg"
          :aria-label="copy.courses.label"
          autoplay
          muted
          loop
          playsinline
          preload="metadata"
          width="1080"
          height="1080"
        />
      </figure>
    </div>
  </LandingSection>
</template>
