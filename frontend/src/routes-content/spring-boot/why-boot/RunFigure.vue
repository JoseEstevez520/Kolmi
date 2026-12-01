<script setup>
import { computed } from 'vue'
import RBrowser from '../../../components/routes/RBrowser.vue'
import RCode from '../../../components/routes/RCode.vue'
import RTerminal from '../../../components/routes/RTerminal.vue'

// A whole Spring Boot web application, and what happens when it starts and gets a request.
const props = defineProps({ step: { type: Number, required: true } })
const code = `@RestController
@SpringBootApplication
public class MiApp {

    @GetMapping("/saludo")
    String saludo() {
        return "Hola";
    }

    public static void main(String[] args) {
        SpringApplication.run(MiApp.class, args);
    }
}`
const highlight = computed(() => ['', '10-12', '10-12', '5', '6-8', '1-2'][props.step])
const log = computed(() =>
  props.step >= 2
    ? [{ text: 'Tomcat started on port 8080 (http)', kind: 'ok' }, { text: 'Started MiApp in 1.2 seconds' }]
    : [],
)
</script>

<template>
  <div class="grid items-center gap-3 md:grid-cols-[1.35fr_1fr]">
    <RCode :code="code" title="MiApp.java" :highlight="highlight" />
    <div class="grid gap-3">
      <RTerminal :lines="log" title="Lo que dice al arrancar (recortado)" :rows="2" />
      <div class="rt-blue rt-move" :class="step >= 4 ? '' : 'rt-gone'">
        <RBrowser url="localhost:8080/saludo" :lit="step === 4">
          <div class="grid h-20 place-items-center text-2xl font-bold">Hola</div>
        </RBrowser>
      </div>
    </div>
  </div>
</template>
