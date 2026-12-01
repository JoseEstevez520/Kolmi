<script setup>
import RCode from '../RCode.vue'

// A link written with th:href: it names a route of the application, and the browser gets a plain
// link. Its data: { template: { code, title }, route: { code, title }, plain: { code, title },
// without: { code, title }, under: { code, title } }
defineProps({ step: { type: Number, required: true }, data: { type: Object, required: true } })
</script>

<template>
  <div class="relative min-h-60">
    <div class="rt-move absolute inset-0 grid content-center gap-3 md:grid-cols-2 md:items-center" :class="step === 0 ? '' : 'rt-gone'">
      <RCode :code="data.template.code" lang="thymeleaf" :title="data.template.title" highlight="1" />
      <RCode :code="data.route.code" :title="data.route.title" class="rt-small" />
    </div>
    <div class="rt-move absolute inset-0 grid content-center gap-3" :class="step === 1 ? '' : 'rt-gone'">
      <RCode :code="data.plain.code" lang="thymeleaf" :title="data.plain.title" />
    </div>
    <div class="rt-move absolute inset-0 grid content-center gap-3" :class="step === 2 ? '' : 'rt-gone'">
      <RCode :code="data.without.code" lang="thymeleaf" :title="data.without.title" />
      <RCode :code="data.under.code" lang="thymeleaf" :title="data.under.title" />
    </div>
  </div>
</template>
