<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { SandboxFrame } from 'elastic-ui'
import sandboxRuntime from 'elastic-ui/sandbox-runtime.js?url'
import { useGate } from './reader.js'

// A piece written as code and kept with the lesson's data: it runs in the sandbox, where it cannot
// reach the app. It talks to the reader only through messages: it says `ready`, `wrong`, `count`
// (n) or `solved`, and the reader tells it the step it is on. The page decides what those mean.
const props = defineProps({
  piece: { type: String, required: true },
  label: { type: String, default: '' },
  height: { type: Number, default: 240 },
  step: { type: Number, default: 0 },
})
const gate = useGate()
const root = ref(null)
const frame = () => root.value?.querySelector('iframe')

const tell = () => frame()?.contentWindow?.postMessage({ type: 'kolmi:props', step: props.step }, '*')

function onMessage(e) {
  const f = frame()
  if (!f || e.source !== f.contentWindow || e.data?.type !== 'kolmi:piece') return
  const { event, n } = e.data
  if (event === 'ready') tell()
  else if (!gate) return
  else if (event === 'wrong') gate.wrong()
  else if (event === 'count') gate.setCount(Number(n) || 0)
  else if (event === 'solved') gate.setCount(gate.total)
}
onMounted(() => window.addEventListener('message', onMessage))
// A drawing that fails as it runs leaves the page: the scene's sentences still tell the idea.
const broken = ref(false)
function onError(message) {
  console.warn('A lesson piece could not run:', message)
  broken.value = true
}
onBeforeUnmount(() => window.removeEventListener('message', onMessage))
watch(() => props.step, tell)
</script>

<template>
  <div v-if="!broken" ref="root">
    <SandboxFrame :piece="piece" :runtime="sandboxRuntime" :label="label" :height="height" bare @error="onError" />
  </div>
</template>
