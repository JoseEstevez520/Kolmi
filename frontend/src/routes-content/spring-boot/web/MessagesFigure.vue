<script setup>
import { computed } from 'vue'
import RBrowser from '../../../components/routes/RBrowser.vue'
import RCode from '../../../components/routes/RCode.vue'

// What really travels: the text of a request, the text of its response, and what the browser
// draws from it.
const props = defineProps({ step: { type: Number, required: true } })
const request = `GET /saludo HTTP/1.1
Host: localhost:8080`
const response = `HTTP/1.1 200
Content-Type: text/html

<h1>Hola</h1>`
const reqLines = computed(() => (props.step === 1 ? '1' : ''))
const resLines = computed(() => ['', '', '1', '2-4', ''][props.step])
</script>

<template>
  <div class="mx-auto grid max-w-2xl gap-3">
    <div class="rt-move" :class="step >= 2 ? 'opacity-50' : ''">
      <RCode :code="request" lang="http" title="Petición" :highlight="reqLines" />
    </div>
    <div class="grid items-stretch gap-3" :class="step === 4 ? 'sm:grid-cols-[1.2fr_1fr]' : ''">
      <div class="rt-move" :class="step >= 2 ? '' : 'rt-gone'">
        <RCode :code="response" lang="http" title="Respuesta" :highlight="resLines" />
      </div>
      <div v-if="step === 4" class="rt-appear rt-blue">
        <RBrowser url="localhost:8080/saludo" lit>
          <div class="grid h-20 place-items-center text-3xl font-bold">Hola</div>
        </RBrowser>
      </div>
    </div>
  </div>
</template>
