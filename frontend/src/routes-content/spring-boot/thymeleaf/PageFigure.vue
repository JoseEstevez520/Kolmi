<script setup>
import { ChevronRight, FileCode2, Folder } from '@lucide/vue'
import RCode from '../../../components/routes/RCode.vue'
import MiniPage from './MiniPage.vue'
import { ThymeleafLogo } from '../../../components/routes/logos.js'

// From a fixed page to a template with a hole, and who fills it.
defineProps({ step: { type: Number, required: true } })
const fixed = '<h1>Bienvenida</h1>'
const hole = '<h1 th:text="${producto}">Producto</h1>'
const files = ['oferta-teclado.html', 'oferta-raton.html', 'oferta-pantalla.html']
const parts = [
  { code: 'th:text', say: 'pon aquí un dato', color: 'amber' },
  { code: '${producto}', say: 'el dato llamado producto', color: 'cyan' },
  { code: 'Producto', say: 'solo un ejemplo', color: 'grey' },
]
</script>

<template>
  <div class="relative min-h-72">
    <!-- 0: a page that never changes -->
    <div class="rt-move absolute inset-0 grid items-center gap-4 md:grid-cols-2" :class="step === 0 ? '' : 'rt-gone'">
      <RCode :code="fixed" lang="thymeleaf" title="templates/inicio.html" />
      <MiniPage :els="[{ tag: 'h1', text: 'Bienvenida' }]" url="localhost:8080/inicio" min-h="4rem" />
    </div>

    <!-- 1: one page per product would be endless -->
    <div class="rt-move absolute inset-0 grid content-center justify-items-center gap-2" :class="step === 1 ? '' : 'rt-gone'">
      <div class="rt-window w-full max-w-sm p-3 font-mono text-label">
        <div class="flex items-center gap-2 text-fg-muted"><Folder class="size-4" aria-hidden="true" />templates/</div>
        <div v-for="f in files" :key="f" class="ml-5 mt-1 flex items-center gap-2 px-2 py-1"><FileCode2 class="size-4 text-fg-muted" aria-hidden="true" />{{ f }}</div>
        <div class="ml-5 mt-1 px-2 py-1 text-fg-muted">… y otro por cada producto</div>
      </div>
    </div>

    <!-- 2 and 3: the template and its parts -->
    <div class="rt-move absolute inset-0 grid content-center justify-items-center gap-4" :class="step === 2 || step === 3 ? '' : 'rt-gone'">
      <RCode :code="hole" lang="thymeleaf" title="templates/oferta.html" class="max-w-lg" />
      <div class="rt-move flex flex-wrap justify-center gap-2" :class="step === 3 ? '' : 'opacity-0'">
        <div v-for="p in parts" :key="p.code" :class="`rt-${p.color}`" class="rt-part grid justify-items-center gap-0.5 px-3.5 py-2 text-center">
          <code class="font-mono text-label font-semibold rt-ink">{{ p.code }}</code>
          <span class="text-meta text-fg-secondary">{{ p.say }}</span>
        </div>
      </div>
    </div>

    <!-- 4: Thymeleaf fills it -->
    <div class="rt-move absolute inset-0 grid grid-cols-[1.3fr_auto_1.15fr_auto_1fr] items-center gap-2" :class="step === 4 ? '' : 'rt-gone'">
      <RCode :code="hole" lang="thymeleaf" title="oferta.html" class="rt-small" />
      <ChevronRight class="size-5 text-fg-muted" aria-hidden="true" />
      <div class="rt-part rt-green grid justify-items-center gap-1.5 px-3 py-4 text-center">
        <ThymeleafLogo class="!size-9" />
        <b class="text-label">Thymeleaf</b>
        <span class="rt-part rt-cyan rt-lit !rounded-lg whitespace-nowrap px-2 py-0.5 font-mono text-meta">producto: "Teclado"</span>
      </div>
      <ChevronRight class="size-5 text-fg-muted" aria-hidden="true" />
      <MiniPage :els="[{ tag: 'h1', text: 'Teclado' }]" min-h="4rem" lit />
    </div>
  </div>
</template>
