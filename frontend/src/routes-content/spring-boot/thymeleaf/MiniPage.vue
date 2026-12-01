<script setup>
import { computed } from 'vue'
import RBrowser from '../../../components/routes/RBrowser.vue'
import PageEls from './PageEls.vue'
import { render } from './engine.js'

// A browser showing a page that Thymeleaf filled: the template and the Model go in, the page
// comes out. `els` can be given already rendered.
const props = defineProps({
  nodes: { type: Array, default: null },
  model: { type: Object, default: () => ({}) },
  fragments: { type: Object, default: () => ({}) },
  els: { type: Array, default: null },
  url: { type: String, default: 'localhost:8080/oferta' },
  lit: { type: Boolean, default: false },
  minH: { type: String, default: '9rem' },
  hint: { type: Boolean, default: true },
})
const out = computed(() => props.els ?? render(props.nodes ?? [], props.model, props.fragments))
</script>

<template>
  <RBrowser :url="url" :lit="lit">
    <div class="grid content-start gap-1 text-left" :style="{ minHeight: minH }">
      <PageEls :els="out" :hint="hint" />
      <span v-if="!out.length" class="m-auto text-meta italic text-fg-muted">La página no tiene nada</span>
    </div>
  </RBrowser>
</template>
