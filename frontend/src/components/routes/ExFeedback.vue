<script setup>
import { Check, X } from '@lucide/vue'
import RText from './RText.vue'
import RWhy from './RWhy.vue'

// The line under an exercise, the same in all of them: whether it went well, a «why?» that opens
// only when asked, and whatever the exercise needs to offer next (the default slot, to the right).
// An icon goes with the colour, so the verdict does not rest on the colour alone.
defineProps({
  kind: { type: String, default: '' }, // good | bad | '' (nothing yet)
  text: { type: String, default: '' },
  why: { type: String, default: '' },
})
</script>

<template>
  <div class="flex min-h-8 flex-wrap items-center gap-x-3 gap-y-2 text-label" :class="kind === 'good' ? 'text-success' : kind === 'bad' ? 'text-danger' : ''" role="status">
    <template v-if="kind">
      <span class="inline-flex items-center gap-1.5">
        <Check v-if="kind === 'good'" class="size-4 flex-none" aria-hidden="true" />
        <X v-else class="size-4 flex-none" aria-hidden="true" />
        <RText :text="text" />
      </span>
      <RWhy :text="why" />
    </template>
    <slot />
  </div>
</template>
