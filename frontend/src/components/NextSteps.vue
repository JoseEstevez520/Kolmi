<script setup>
import { Button } from 'elastic-ui'

// Where to go next, none of it counted and all of it ignorable: an icon and a very short name each,
// linking to the real page. `pick` lets a screen that is about to leave (the first run) tidy up first.
defineProps({
  items: { type: Array, required: true }, // [{ id, icon, label, to }]
})
const emit = defineEmits(['pick'])
</script>

<template>
  <nav class="flex flex-wrap items-center gap-1 sm:gap-2" :aria-label="$t('nextSteps.title')">
    <Button
      v-for="item in items"
      :key="item.id"
      variant="ghost"
      :icon="item.icon"
      :to="item.to"
      @click="emit('pick', item)"
    >
      {{ item.label }}
    </Button>
  </nav>
</template>
