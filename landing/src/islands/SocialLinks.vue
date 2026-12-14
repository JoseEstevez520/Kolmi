<script setup>
import { IconLink, IconLinks } from 'elastic-ui'
import { useCopy } from '../i18n.js'
import { socialsFor } from '../socials.js'

// The footer's links, the icon alone, opening into its name when pointed at, with no tray (as the
// people in my portfolio's posts). An island: the opening needs the pointer. On a phone there is
// no pointer, so the footer shows plain marks there and this is hidden.
const props = defineProps({ locale: { type: String, required: true } })
const copy = useCopy(props.locale)
const socials = socialsFor(copy)
</script>

<template>
  <IconLinks variant="ghost" :label="copy.footer.contact" class="hidden sm:flex">
    <IconLink v-for="link in socials" :key="link.href" :icon="link.icon" :label="link.label" :href="link.href" />
  </IconLinks>
</template>
