<script setup>
import { computed } from 'vue'
import RCode from '../../../components/routes/RCode.vue'
import RTerminal from '../../../components/routes/RTerminal.vue'

// The compiler reads @Override, and says so when the mark is wrong.
const props = defineProps({ step: { type: Number, required: true } })
const interfaz = `public interface Mensajero {
    void enviar(String texto);
}`
const classes = [
  `public class Sms implements Mensajero {
    @Override
    public void enviar(String texto) { … }
}`,
  `public class Sms implements Mensajero {
    @Override
    public void envia(String texto) { … }
}`,
  `public class Sms implements Mensajero {
    @Overide
    public void enviar(String texto) { … }
}`,
]
const terminal = [
  [{ text: 'javac Sms.java', kind: 'cmd' }, { text: '(sin mensajes: compila)', kind: 'ok' }],
  [{ text: 'javac Sms.java', kind: 'cmd' }, { text: 'Sms.java:2: error: method does not override or implement a method from a supertype', kind: 'err' }],
  [{ text: 'javac Sms.java', kind: 'cmd' }, { text: 'Sms.java:2: error: cannot find symbol', kind: 'err' }],
]
const highlight = computed(() => '2')
</script>

<template>
  <div class="mx-auto grid max-w-2xl gap-3">
    <RCode :code="interfaz" title="Mensajero.java" class="opacity-70" />
    <div :key="step" class="rt-appear"><RCode :code="classes[step]" title="Sms.java" :highlight="highlight" /></div>
    <RTerminal :key="`t-${step}`" :lines="terminal[step]" :rows="2" />
  </div>
</template>
