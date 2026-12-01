<script setup>
import { computed, onBeforeUnmount, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Check, ChevronRight, Send } from '@lucide/vue'
import { useGate } from '../../../components/routes/reader.js'
import { reducedMotion } from '../../../components/routes/scroll.js'
import ExFeedback from '../../../components/routes/ExFeedback.vue'
import RCode from '../../../components/routes/RCode.vue'
import RText from '../../../components/routes/RText.vue'

// «Get the three codes»: a controller on one side and, on the other, a little client where you
// choose the method, write the address and send. What comes back depends only on the code, so you
// find out by trying. Done when the server has answered 200, 404 and 405.
const props = defineProps({
  code: { type: String, required: true },
  routes: { type: Array, required: true }, // [{ method, path, line, page }]
  methods: { type: Array, default: () => ['GET', 'POST'] },
  tries: { type: Array, default: () => [] }, // suggested addresses
})
const { t } = useI18n()
const gate = useGate()

const method = ref(props.methods[0])
const path = ref(props.tries[0] ?? '/')
const sent = ref(null) // { method, path, status, line }
const going = ref(false)
const found = reactive({ 200: false, 404: false, 405: false })
let timer
onBeforeUnmount(() => clearTimeout(timer))

const GOALS = [
  { code: 200, text: 'Contesta', color: 'success' },
  { code: 404, text: 'No existe', color: 'warning' },
  { code: 405, text: 'Otro método', color: 'danger' },
]
const done = computed(() => GOALS.every((g) => found[g.code]))

function answer(m, p) {
  const same = props.routes.filter((r) => r.path === p)
  const hit = same.find((r) => r.method === m)
  if (hit) return { status: 200, line: hit.line, page: hit.page }
  if (same.length) return { status: 405, line: same[0].line, allowed: same[0].method }
  return { status: 404, line: 0 }
}

function send() {
  if (going.value) return
  const m = method.value
  const p = path.value.trim() || '/'
  going.value = true
  sent.value = null
  timer = setTimeout(() => {
    going.value = false
    const a = answer(m, p)
    sent.value = { method: m, path: p, ...a }
    if (!found[a.status]) {
      found[a.status] = true
      gate.setCount(GOALS.filter((g) => found[g.code]).length)
    }
  }, reducedMotion() ? 0 : 450)
}

const tone = (s) => (s === 200 ? 'success' : s === 404 ? 'warning' : 'danger')
const sentence = computed(() => {
  const s = sent.value
  if (!s) return ''
  if (s.status === 200) return `La ruta \`${s.path}\` está en el controlador y es para \`${s.method}\`: Spring llama al método y envía lo que devuelve.`
  if (s.status === 405) return `La ruta \`${s.path}\` sí existe, pero solo para \`${s.allowed}\`, no para \`${s.method}\`.`
  return `Ninguna ruta del controlador es exactamente \`${s.path}\`, así que no hay método al que llamar.`
})
</script>

<template>
  <div data-exercise="statuslab">
    <div class="grid items-start gap-3 md:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)]">
      <RCode :code="code" :highlight="sent && sent.line ? String(sent.line) : ''" title="Controlador" class="rt-small !bg-bg" />

      <div class="grid min-w-0 grid-cols-[minmax(0,1fr)] gap-3">
        <div class="rounded-[18px] bg-bg p-3">
          <div class="mb-2 flex gap-1.5" role="group" aria-label="Método">
            <button
              v-for="m in methods"
              :key="m"
              type="button"
              :data-method="m"
              class="rt-btn !px-3 !py-1 font-mono"
              :class="method === m && '!bg-fg !text-bg'"
              @click="method = m"
            >{{ m }}</button>
          </div>
          <div class="flex gap-2">
            <input
              v-model="path"
              type="text"
              spellcheck="false"
              autocomplete="off"
              aria-label="Ruta"
              data-path
              class="min-w-0 flex-1 rounded-xl bg-bg-muted px-3 py-2 font-mono text-ui focus-visible:outline-2 focus-visible:outline-fg"
              @keydown.enter="send"
            />
            <button type="button" data-send class="rt-btn rt-btn-solid inline-flex items-center gap-1.5" :disabled="going" @click="send">
              <Send class="size-4" aria-hidden="true" />Enviar
            </button>
          </div>
          <div v-if="tries.length" class="mt-2 flex flex-wrap gap-1.5">
            <button v-for="p in tries" :key="p" type="button" class="rounded-full bg-bg-muted px-2.5 py-0.5 font-mono text-meta hover:bg-bg-inset" @click="path = p">{{ p }}</button>
          </div>
        </div>

        <div class="grid min-h-[7.5rem] place-items-center rounded-[18px] bg-bg p-3 text-center" role="status">
          <span v-if="going" class="font-mono text-label text-fg-muted">{{ method }} {{ path }} …</span>
          <div v-else-if="sent" :key="`${sent.method}${sent.path}${sent.status}`" class="rt-appear grid justify-items-center gap-1.5">
            <span class="rounded-full px-4 py-1 font-mono text-xl font-bold" :class="tone(sent.status) === 'success' ? 'bg-success/20 text-success' : tone(sent.status) === 'warning' ? 'bg-warning/20 text-fg' : 'bg-danger/15 text-danger'">{{ sent.status }}</span>
            <p class="!m-0 max-w-[34ch] text-label text-fg-secondary"><RText :text="sentence" /></p>
          </div>
          <span v-else class="text-label text-fg-muted">Elige un método, escribe una ruta y envía.</span>
        </div>
      </div>
    </div>

    <ul class="mt-3 flex flex-wrap gap-2" aria-label="Códigos que faltan">
      <li v-for="g in GOALS" :key="g.code" class="inline-flex items-center gap-2 rounded-full px-3.5 py-1.5 text-label" :class="found[g.code] ? 'bg-success/15' : 'bg-bg'">
        <Check v-if="found[g.code]" class="size-4 text-success" aria-hidden="true" />
        <span v-else class="size-4 rounded-full border border-dashed border-fg-muted" aria-hidden="true" />
        <b class="font-mono">{{ g.code }}</b><span class="text-fg-secondary">{{ g.text }}</span>
      </li>
    </ul>
    <ExFeedback class="mt-2" :kind="done ? 'good' : ''" :text="done ? 'Los tres, conseguidos.' : ''" why="">
      <span v-if="!done" class="inline-flex items-center gap-1 text-label text-fg-muted"><ChevronRight class="size-4" aria-hidden="true" />Consigue que el servidor conteste cada uno de los tres.</span>
    </ExFeedback>
  </div>
</template>
