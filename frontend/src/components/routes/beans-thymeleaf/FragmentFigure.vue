<script setup>
import RCode from '../RCode.vue'

// The same header copied into every page, and then kept once as a fragment. Its data:
// { copied: [{ title, code }], fragment: { title, code }, used: [{ title, code }] }
defineProps({ step: { type: Number, required: true }, data: { type: Object, required: true } })
</script>

<template>
  <div class="relative min-h-72">
    <div class="rt-move absolute inset-0 grid content-center gap-3 md:grid-cols-2" :class="step === 0 ? '' : 'rt-gone'">
      <RCode v-for="f in data.copied" :key="f.title" :code="f.code" lang="thymeleaf" :title="f.title" class="rt-small" highlight="1-3" />
    </div>
    <div class="rt-move absolute inset-0 grid content-center justify-items-center" :class="step === 1 ? '' : 'rt-gone'">
      <RCode :code="data.fragment.code" lang="thymeleaf" :title="data.fragment.title" class="w-full max-w-md" highlight="1" />
    </div>
    <div class="rt-move absolute inset-0 grid content-center gap-3 md:grid-cols-[1fr_1fr]" :class="step === 2 ? '' : 'rt-gone'">
      <RCode v-for="f in data.used" :key="f.title" :code="f.code" lang="thymeleaf" :title="f.title" class="rt-small" highlight="1" />
      <div class="md:col-span-2"><RCode :code="data.fragment.code" lang="thymeleaf" :title="data.fragment.title" class="rt-small" /></div>
    </div>
  </div>
</template>
