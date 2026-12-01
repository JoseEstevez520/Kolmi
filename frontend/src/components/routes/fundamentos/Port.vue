<script setup>
import { ref } from 'vue'
import RCode from '../RCode.vue'
import RTerminal from '../RTerminal.vue'

// Change the one setting and watch where the application ends up waiting. The first port is the
// default (nothing written); texts take `{port}`.
const props = defineProps({
  ports: { type: Array, required: true },
  aria: { type: String, default: '' },
  none: { type: String, required: true }, // the button for the default
  set: { type: String, required: true }, // the button for the others
  file: { type: String, required: true },
  property: { type: String, required: true },
  log: { type: String, required: true },
  url: { type: String, required: true },
})
const port = ref(props.ports[0])
const fill = (tpl, p) => tpl.replace('{port}', p)
const [before, after] = props.url.split('{port}')
</script>

<template>
  <div class="mx-auto mt-5 grid max-w-xl gap-3">
    <div class="flex flex-wrap justify-center gap-2" role="group" :aria-label="aria">
      <button
        v-for="p in ports"
        :key="p"
        type="button"
        class="rounded-xl px-4 py-2 text-label font-medium transition-colors focus-visible:outline-2 focus-visible:outline-fg"
        :class="port === p ? 'bg-fg text-bg' : 'bg-bg-muted hover:bg-bg-inset'"
        :aria-pressed="port === p"
        @click="port = p"
      >{{ p === ports[0] ? none : fill(set, p) }}</button>
    </div>
    <RCode :key="`code-${port}`" :code="port === ports[0] ? ' ' : `${property}=${port}`" lang="props" :title="file" class="rt-appear" />
    <RTerminal :key="`log-${port}`" :lines="[{ text: fill(log, port), kind: 'ok' }]" :rows="1" />
    <p class="!mb-0 text-center font-mono !text-lg">{{ before }}<b class="text-fg">{{ port }}</b>{{ after }}</p>
  </div>
</template>
