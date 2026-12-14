<script setup>
import { Button } from 'elastic-ui'
import { copyFor, LANGUAGE_NAMES, otherLocale, PATHS } from '../i18n.js'

// Switches between the two languages by linking to the other page, not by swapping texts in place:
// each language has its own URL, so the link works without JavaScript. It shows the other language
// by its own name, so whoever needs it can read it in either.
const props = defineProps({ locale: { type: String, required: true } })
const copy = copyFor(props.locale)
const next = otherLocale(props.locale)
</script>

<template>
  <Button variant="ghost" size="sm" :href="PATHS[next]" :hreflang="next" :aria-label="copy.nav.switchLocale">
    <span :lang="next">{{ LANGUAGE_NAMES[next] }}</span>
  </Button>
</template>
