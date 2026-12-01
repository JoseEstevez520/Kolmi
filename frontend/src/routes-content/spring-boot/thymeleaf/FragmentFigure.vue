<script setup>
import RCode from '../../../components/routes/RCode.vue'

// The same header copied into every page, and then kept once as a fragment.
defineProps({ step: { type: Number, required: true } })
const header = `<header>
    <a th:href="@{/oferta}">Oferta</a>
</header>`
const copied = [
  { title: 'oferta.html', code: `${header}\n<h1 th:text="\${producto}">Producto</h1>` },
  { title: 'contacto.html', code: `${header}\n<h1>Contacto</h1>` },
]
const fragment = `<header th:fragment="cabecera">
    <a th:href="@{/oferta}">Oferta</a>
</header>`
const used = [
  { title: 'oferta.html', code: '<div th:replace="~{fragmentos :: cabecera}"></div>\n<h1 th:text="${producto}">Producto</h1>' },
  { title: 'contacto.html', code: '<div th:replace="~{fragmentos :: cabecera}"></div>\n<h1>Contacto</h1>' },
]
</script>

<template>
  <div class="relative min-h-72">
    <div class="rt-move absolute inset-0 grid content-center gap-3 md:grid-cols-2" :class="step === 0 ? '' : 'rt-gone'">
      <RCode v-for="f in copied" :key="f.title" :code="f.code" lang="thymeleaf" :title="f.title" class="rt-small" highlight="1-3" />
    </div>
    <div class="rt-move absolute inset-0 grid content-center justify-items-center" :class="step === 1 ? '' : 'rt-gone'">
      <RCode :code="fragment" lang="thymeleaf" title="templates/fragmentos.html" class="w-full max-w-md" highlight="1" />
    </div>
    <div class="rt-move absolute inset-0 grid content-center gap-3 md:grid-cols-[1fr_1fr]" :class="step === 2 ? '' : 'rt-gone'">
      <RCode v-for="f in used" :key="f.title" :code="f.code" lang="thymeleaf" :title="f.title" class="rt-small" highlight="1" />
      <div class="md:col-span-2"><RCode :code="fragment" lang="thymeleaf" title="templates/fragmentos.html" class="rt-small" /></div>
    </div>
  </div>
</template>
