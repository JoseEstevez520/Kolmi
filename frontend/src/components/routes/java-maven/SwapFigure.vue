<script setup>
import { computed, ref } from 'vue'
import RCode from '../RCode.vue'
import RTerminal from '../RTerminal.vue'
import { icon } from './icons.js'

// Plug one piece or the other into the same holder and run it. The pieces, their names, the
// program and what it writes come from the lesson's data; `{id}` and `{prefix}` stand for the piece.
const props = defineProps({
  kinds: { type: Array, required: true }, // [{ id, icon, color, prefix }]
  holder: { type: String, required: true }, // the object that has the gap
  group: { type: String, default: '' }, // aria label of the gap
  plug: { type: String, default: '' }, // label before the piece's name on its button
  program: { type: String, required: true }, // with `{id}`
  screen: { type: String, default: 'Pantalla' },
  result: { type: String, required: true }, // with `{prefix}`
})
const picked = ref(props.kinds[0])
const code = computed(() => props.program.replaceAll('{id}', picked.value.id))
const out = computed(() => props.result.replaceAll('{prefix}', picked.value.prefix))
</script>

<template>
  <div class="mx-auto grid max-w-xl gap-4">
    <div class="flex items-center justify-center gap-3">
      <div class="rt-part rt-violet flex items-center gap-3 py-3 pl-4 pr-3">
        <component :is="icon('bell')" class="size-7 rt-ink" aria-hidden="true" />
        <span class="font-semibold">{{ holder }}</span>
        <span class="grid h-16 w-32 place-items-center rounded-[14px] border-2 border-dashed border-fg-muted p-1">
          <span :key="picked.id" class="rt-part rt-appear flex size-full items-center justify-center gap-2 font-semibold" :class="`rt-${picked.color}`">
            <component :is="icon(picked.icon)" class="size-5 rt-ink" aria-hidden="true" />{{ picked.id }}
          </span>
        </span>
      </div>
    </div>
    <div class="flex justify-center gap-2" role="group" :aria-label="group">
      <button
        v-for="k in kinds"
        :key="k.id"
        type="button"
        class="inline-flex items-center gap-2 rounded-xl px-4 py-2 text-label font-medium transition-colors focus-visible:outline-2 focus-visible:outline-fg"
        :class="picked.id === k.id ? 'bg-fg text-bg' : 'bg-bg-muted hover:bg-bg-inset'"
        :aria-pressed="picked.id === k.id"
        @click="picked = k"
      ><component :is="icon(k.icon)" class="size-4" aria-hidden="true" />{{ plug }} {{ k.id }}</button>
    </div>
    <RCode :key="picked.id" :code="code" />
    <RTerminal :key="`out-${picked.id}`" :title="screen" :lines="[{ text: out }]" :rows="1" />
  </div>
</template>
