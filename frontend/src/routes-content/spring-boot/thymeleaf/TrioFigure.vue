<script setup>
import { computed } from 'vue'
import RCode from '../../../components/routes/RCode.vue'
import MiniPage from './MiniPage.vue'
import ModelTable from './ModelTable.vue'
import { flat, render, source } from './engine.js'

// The three things that meet in this lesson, always in the same places: the template on the left,
// and on the right the Model that feeds it and the page that comes out.
const props = defineProps({
  nodes: { type: Array, required: true },
  model: { type: Object, required: true },
  title: { type: String, default: 'oferta.html' },
  highlight: { type: String, default: '' }, // lines of the template to stand out
  lit: { type: Array, default: () => [] }, // Model rows to stand out
  pageLit: { type: Boolean, default: false },
  showModel: { type: Boolean, default: true },
  showPage: { type: Boolean, default: true },
  fragments: { type: Object, default: () => ({}) },
  minH: { type: String, default: '6rem' },
  els: { type: Array, default: null }, // a page already made, instead of rendering
  url: { type: String, default: 'localhost:8080/oferta' },
})
const out = computed(() => props.els ?? render(props.nodes, props.model, props.fragments))
const key = computed(() => JSON.stringify(flat(out.value)))
</script>

<template>
  <div class="grid gap-3">
    <RCode :code="source(nodes)" lang="thymeleaf" :title="title" :highlight="highlight" />
    <div class="grid items-start gap-3 sm:grid-cols-2">
      <ModelTable v-if="showModel" :model="model" :lit="lit" />
      <div v-if="showPage" :key="key" class="rt-appear" :class="!showModel && 'sm:col-span-2 sm:mx-auto sm:w-1/2'"><MiniPage :els="out" :lit="pageLit" :min-h="minH" :url="url" /></div>
    </div>
  </div>
</template>
