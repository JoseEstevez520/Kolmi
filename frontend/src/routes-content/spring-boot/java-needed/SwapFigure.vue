<script setup>
import { computed, ref } from 'vue'
import { Bell, Mail, Smartphone } from '@lucide/vue'
import RCode from '../../../components/routes/RCode.vue'
import RTerminal from '../../../components/routes/RTerminal.vue'

// Plug one piece or the other into the same Avisador and run it.
const kinds = [
  { id: 'Correo', icon: Mail, color: 'blue', prefix: 'Correo' },
  { id: 'Sms', icon: Smartphone, color: 'pink', prefix: 'SMS' },
]
const picked = ref(kinds[0])
const program = computed(() => `Avisador avisador = new Avisador(new ${picked.value.id}());
avisador.avisar("Ya está");`)
</script>

<template>
  <div class="mx-auto grid max-w-xl gap-4">
    <div class="flex items-center justify-center gap-3">
      <div class="rt-part rt-violet flex items-center gap-3 py-3 pl-4 pr-3">
        <Bell class="size-7 rt-ink" aria-hidden="true" />
        <span class="font-semibold">Avisador</span>
        <!-- The gap of type Mensajero. -->
        <span class="grid h-16 w-32 place-items-center rounded-[14px] border-2 border-dashed border-fg-muted p-1">
          <span :key="picked.id" class="rt-part rt-appear flex size-full items-center justify-center gap-2 font-semibold" :class="`rt-${picked.color}`">
            <component :is="picked.icon" class="size-5 rt-ink" aria-hidden="true" />{{ picked.id }}
          </span>
        </span>
      </div>
    </div>
    <div class="flex justify-center gap-2" role="group" aria-label="Mensajero">
      <button
        v-for="k in kinds"
        :key="k.id"
        type="button"
        class="inline-flex items-center gap-2 rounded-xl px-4 py-2 text-label font-medium transition-colors focus-visible:outline-2 focus-visible:outline-fg"
        :class="picked.id === k.id ? 'bg-fg text-bg' : 'bg-bg-muted hover:bg-bg-inset'"
        :aria-pressed="picked.id === k.id"
        @click="picked = k"
      ><component :is="k.icon" class="size-4" aria-hidden="true" />Enchufar {{ k.id }}</button>
    </div>
    <RCode :key="picked.id" :code="program" />
    <RTerminal :key="`out-${picked.id}`" title="Pantalla" :lines="[{ text: `${picked.prefix}: Ya está` }]" :rows="1" />
  </div>
</template>
