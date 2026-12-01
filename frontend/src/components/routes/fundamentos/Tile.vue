<script setup>
import { logo } from './icons.js'

// The big tile of an opening or closing block: an icon (or a logo) alone, centred.
defineProps({
  icon: { type: String, required: true },
  color: { type: String, default: 'blue' },
  size: { type: Number, default: 0 }, // 16 | 24; 0 keeps the tile's own size
})
const sizes = { 16: '!size-16', 24: '!size-24' }
</script>

<template>
  <span class="rt-tile rt-ink mx-auto" :class="`rt-${color}`"><component :is="logo(icon)" :class="sizes[size]" aria-hidden="true" /></span>
</template>
