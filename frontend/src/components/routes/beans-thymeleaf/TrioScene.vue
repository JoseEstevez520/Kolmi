<script setup>
import TrioFigure from './TrioFigure.vue'
import { toModel } from './models.js'

// A scene that shows the template, the Model and the page at each step. Its data:
// { title, url, steps: [the props of TrioFigure for each step] }
defineProps({ step: { type: Number, required: true }, data: { type: Object, required: true } })
</script>

<template>
  <TrioFigure v-bind="{ title: data.title, url: data.url, ...data.steps[step], model: toModel(data.steps[step].model) }" />
</template>
