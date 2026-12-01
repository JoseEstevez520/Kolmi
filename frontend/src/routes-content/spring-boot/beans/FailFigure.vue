<script setup>
import { computed } from 'vue'
import RCode from '../../../components/routes/RCode.vue'
import RTerminal from '../../../components/routes/RTerminal.vue'

// The two ways asking for a bean goes wrong, with Spring's own words, and the two ways out.
const props = defineProps({ step: { type: Number, required: true } })
const terminals = [
  [
    { text: 'APPLICATION FAILED TO START', kind: 'err' },
    { text: "Parameter 0 of constructor in com.ejemplo.tienda.Avisador required a bean of type 'com.ejemplo.tienda.Mensajero' that could not be found." },
  ],
  [
    { text: 'APPLICATION FAILED TO START', kind: 'err' },
    { text: 'Parameter 0 of constructor in com.ejemplo.tienda.Avisador required a single bean, but 2 were found:' },
    { text: '  - correo' },
    { text: '  - sms' },
  ],
  [{ text: 'Started TiendaApplication in 1.3 seconds', kind: 'ok' }],
  [{ text: 'Started TiendaApplication in 1.3 seconds', kind: 'ok' }],
]
const codes = [
  `public class Correo implements Mensajero { … }   // sin marca\n\n@Service\npublic class Avisador {\n    public Avisador(Mensajero mensajero) { … }\n}`,
  `@Component\npublic class Correo implements Mensajero { … }\n\n@Component\npublic class Sms implements Mensajero { … }`,
  `@Component\n@Primary\npublic class Sms implements Mensajero { … }`,
  `public Avisador(@Qualifier("correo") Mensajero mensajero) {\n    …\n}`,
]
const highlights = ['1', '1,4', '2', '1']
const title = computed(() => ['Correo.java y Avisador.java', 'Correo.java y Sms.java', 'Sms.java', 'Avisador.java'][props.step])
</script>

<template>
  <div class="mx-auto grid max-w-2xl gap-3">
    <div :key="step" class="rt-appear"><RCode :code="codes[step]" :title="title" :highlight="highlights[step]" /></div>
    <RTerminal :key="`t-${step}`" :lines="terminals[step]" :rows="4" title="Al arrancar" />
  </div>
</template>
