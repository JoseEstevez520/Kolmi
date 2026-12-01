<script setup>
// The elements of a rendered page, drawn the way a browser would. An empty one gets a faint
// dashed outline so that «there is a tag, with nothing in it» can be seen.
defineProps({ els: { type: Array, required: true }, hint: { type: Boolean, default: true } })
const cls = {
  h1: 'text-xl font-bold leading-tight',
  p: 'text-label',
  li: 'text-label',
  a: 'text-label text-[#2563eb] underline',
}
</script>

<template>
  <template v-for="(e, i) in els" :key="i">
    <ul v-if="e.tag === 'ul'" class="my-0.5 list-disc pl-5"><PageEls :els="e.children ?? []" :hint="hint" /></ul>
    <header v-else-if="e.tag === 'header'" class="mb-1.5 border-b border-bg-inset pb-1.5"><PageEls :els="e.children ?? []" :hint="hint" /></header>
    <component :is="e.tag === 'li' ? 'li' : 'div'" v-else :class="cls[e.tag]" :data-tag="e.tag">
      <span v-if="e.text === '' && hint" class="inline-block min-w-12 rounded border border-dashed border-fg-muted/50 px-1 text-meta font-normal italic text-fg-muted" title="Etiqueta vacía">vacía</span>
      <span v-else-if="e.tag === 'a'" class="text-[#2563eb] underline">{{ e.text }}</span>
      <template v-else>{{ e.text }}</template>
    </component>
  </template>
</template>
