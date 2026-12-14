<script setup>
import { ScrollIndicator } from 'elastic-ui'

// elastic-ui's ScrollIndicator, which follows the scroll. An island of its own file rather than
// the library's part hydrated directly: that would make the whole library the island's entry.
</script>

<template>
  <ScrollIndicator />
</template>
