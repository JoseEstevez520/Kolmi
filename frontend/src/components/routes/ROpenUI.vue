<script setup>
import { shallowRef } from 'vue'
import { loadPageRenderer } from '../../lib/openui/load.js'

// A piece of a lesson written in OpenUI Lang, with the course catalogue (catalog.js), drawn by the
// same renderer as a page of notes. The course generator writes its visuals this way; the renderer
// loads on demand, the first time a lesson has one.
defineProps({ source: { type: String, required: true } })
const openui = shallowRef(null)
loadPageRenderer().then((loaded) => (openui.value = loaded))
const onErrors = (errors) => errors.length && console.warn('A lesson piece has errors:', errors)
</script>

<template>
  <div class="w-full text-left">
    <component :is="openui.Renderer" v-if="openui" :response="source" :library="openui.courseLibrary" :on-error="onErrors" />
  </div>
</template>
