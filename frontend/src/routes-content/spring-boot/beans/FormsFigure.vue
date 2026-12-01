<script setup>
import { computed } from 'vue'
import RCode from '../../../components/routes/RCode.vue'

// The three places a dependency can be asked for. Only the first is the one to write.
const props = defineProps({ step: { type: Number, required: true } })
const codes = [
  `@Service
public class Avisador {
    private final Mensajero mensajero;

    public Avisador(Mensajero mensajero) {
        this.mensajero = mensajero;
    }
}`,
  `@Service
public class Avisador {
    @Autowired
    private Mensajero mensajero;
}`,
  `@Service
public class Avisador {
    private Mensajero mensajero;

    @Autowired
    public void setMensajero(Mensajero mensajero) {
        this.mensajero = mensajero;
    }
}`,
]
const highlight = computed(() => ['5', '3', '5'][props.step])
const note = computed(() => ['La recomendada', 'En un atributo', 'En un método set'][props.step])
</script>

<template>
  <div class="mx-auto grid max-w-2xl items-center gap-4 sm:grid-cols-[1.6fr_1fr]">
    <div :key="step" class="rt-appear"><RCode :code="codes[step]" title="Avisador.java" :highlight="highlight" /></div>
    <div :key="`n-${step}`" class="rt-appear rt-part px-4 py-4 text-center font-semibold" :class="step === 0 ? 'rt-green' : 'rt-amber'">{{ note }}</div>
  </div>
</template>
