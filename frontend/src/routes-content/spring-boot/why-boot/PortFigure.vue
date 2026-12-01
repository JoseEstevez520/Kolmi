<script setup>
import { ref } from 'vue'
import RCode from '../../../components/routes/RCode.vue'
import RTerminal from '../../../components/routes/RTerminal.vue'

// Change the one setting and watch where the application ends up waiting.
const ports = ['8080', '9000', '3000']
const port = ref('8080')
</script>

<template>
  <div class="mx-auto grid max-w-xl gap-3">
    <div class="flex flex-wrap justify-center gap-2" role="group" aria-label="Ajuste">
      <button
        v-for="p in ports"
        :key="p"
        type="button"
        class="rounded-xl px-4 py-2 text-label font-medium transition-colors focus-visible:outline-2 focus-visible:outline-fg"
        :class="port === p ? 'bg-fg text-bg' : 'bg-bg-muted hover:bg-bg-inset'"
        :aria-pressed="port === p"
        @click="port = p"
      >{{ p === '8080' ? 'Sin ajuste' : `Poner ${p}` }}</button>
    </div>
    <RCode :key="`code-${port}`" :code="port === '8080' ? ' ' : `server.port=${port}`" lang="props" title="application.properties" class="rt-appear" />
    <RTerminal :key="`log-${port}`" :lines="[{ text: `Tomcat started on port ${port} (http)`, kind: 'ok' }]" :rows="1" />
    <p class="!mb-0 text-center font-mono !text-lg">http://localhost:<b class="text-fg">{{ port }}</b>/saludo</p>
  </div>
</template>
