<script setup>
import RCode from '../../../components/routes/RCode.vue'

// A link written with th:href: it names a route of the application, and the browser gets a plain
// link.
defineProps({ step: { type: Number, required: true } })
const tpl = '<a th:href="@{/contacto}">Contacto</a>'
const route = `@GetMapping("/contacto")
String contacto() { … }`
const plain = '<a href="/contacto">Contacto</a>'
const under = '<a href="/tienda/contacto">Contacto</a>'
</script>

<template>
  <div class="relative min-h-60">
    <div class="rt-move absolute inset-0 grid content-center gap-3 md:grid-cols-2 md:items-center" :class="step === 0 ? '' : 'rt-gone'">
      <RCode :code="tpl" lang="thymeleaf" title="templates/oferta.html" highlight="1" />
      <RCode :code="route" title="Tienda.java" class="rt-small" />
    </div>
    <div class="rt-move absolute inset-0 grid content-center gap-3" :class="step === 1 ? '' : 'rt-gone'">
      <RCode :code="plain" lang="thymeleaf" title="Lo que recibe el navegador" />
    </div>
    <div class="rt-move absolute inset-0 grid content-center gap-3" :class="step === 2 ? '' : 'rt-gone'">
      <RCode :code="plain" lang="thymeleaf" title="Sin principio común" />
      <RCode :code="under" lang="thymeleaf" title="Con el principio /tienda" />
    </div>
  </div>
</template>
