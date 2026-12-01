<script setup>
import { ref } from 'vue'
import RTerminal from '../../../components/routes/RTerminal.vue'

// The two ways of starting the application, to try one and the other.
const ways = [
  {
    id: 'run',
    label: 'Mientras programas',
    lines: [
      { text: './mvnw spring-boot:run', kind: 'cmd' },
      { text: 'Tomcat started on port 8080 (http)', kind: 'ok' },
      { text: 'Started TiendaApplication in 1.4 seconds' },
    ],
  },
  {
    id: 'jar',
    label: 'Ya empaquetada',
    lines: [
      { text: './mvnw clean package', kind: 'cmd' },
      { text: 'BUILD SUCCESS', kind: 'ok' },
      { text: 'java -jar target/tienda-0.0.1-SNAPSHOT.jar', kind: 'cmd' },
      { text: 'Tomcat started on port 8080 (http)', kind: 'ok' },
    ],
  },
]
const way = ref(ways[0])
</script>

<template>
  <div class="mx-auto grid max-w-xl gap-3">
    <div class="flex justify-center gap-2" role="group" aria-label="Forma de arrancar">
      <button
        v-for="w in ways"
        :key="w.id"
        type="button"
        class="rounded-xl px-4 py-2 text-label font-medium transition-colors focus-visible:outline-2 focus-visible:outline-fg"
        :class="way.id === w.id ? 'bg-fg text-bg' : 'bg-bg-muted hover:bg-bg-inset'"
        :aria-pressed="way.id === w.id"
        @click="way = w"
      >{{ w.label }}</button>
    </div>
    <RTerminal :key="way.id" :lines="way.lines" :rows="4" title="Terminal (salida recortada)" />
  </div>
</template>
