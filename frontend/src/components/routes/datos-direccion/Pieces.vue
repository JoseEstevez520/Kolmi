<script setup>
// An address (or a part of one) written in pieces: [{ t: text, c?: color }]. A coloured piece is the
// one the lesson is talking about; a `muted` piece is part of the address that nobody reads.
defineProps({ pieces: { type: Array, required: true } })
</script>

<template>
  <span class="font-mono"><template v-for="(p, i) in pieces" :key="i"><span
    v-if="p.c && p.c !== 'muted'"
    class="rt-w rounded px-0.5"
    :class="`rt-${p.c}`"
    style="background: color-mix(in oklab, var(--c) 18%, transparent)"
  >{{ p.t }}</span><span v-else-if="p.c === 'muted'" class="text-fg-muted">{{ p.t }}</span><template v-else>{{ p.t }}</template></template></span>
</template>
