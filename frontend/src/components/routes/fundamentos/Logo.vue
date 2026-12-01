<script setup>
import { logo } from './icons.js'

// A brand logo above a title: large on the first page of a topic, smaller on its practice.
defineProps({ name: { type: String, required: true }, big: { type: Boolean, default: false } })
</script>

<template>
  <component :is="logo(name)" class="mx-auto" :class="big ? 'mb-6 !size-24' : 'mb-5 !size-16'" />
</template>
