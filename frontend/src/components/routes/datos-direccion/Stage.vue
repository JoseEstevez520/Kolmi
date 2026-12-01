<script setup>
import { ChevronDown, Server, Table2 } from '@lucide/vue'
import RBrowser from '../RBrowser.vue'
import RCode from '../RCode.vue'
import RText from '../RText.vue'
import AddressBar from './AddressBar.vue'
import Pieces from './Pieces.vue'

// The one figure of the lesson's scenes. A step is a short list of things to look at, and the data
// says which and what is in each (the code, the addresses, the routes, the values the method gets):
//   { cols?: 2, items: [item] } with item.kind one of
//   address { pieces, lit? } · code { code, title?, highlight? } · map { title, rows: [{ method, pieces, to,
//   state?: lit | faded | bad } | { dots }], foot? } · calls { rows: [{ pieces, code, text }] } ·
//   values { title, rows: [{ name, value, note?, c? }] } · result { code, text } · page { url, els } ·
//   model { rows: { name: value }, lit? } · down {} (a chevron between two things) · caption { text }
// The figure is drawn again at each step, so what is new appears.
defineProps({ step: { type: Number, required: true }, data: { type: Object, required: true } })
const ok = (code) => String(code).startsWith('2')
</script>

<template>
  <div :key="step" class="rt-appear mx-auto grid max-w-3xl items-start gap-3" :class="data.steps[step].cols === 2 && 'md:grid-cols-2'">
    <template v-for="(it, i) in data.steps[step].items" :key="i">
      <!-- an address in the bar of a browser -->
      <AddressBar v-if="it.kind === 'address'" :host="data.host || 'localhost:8080'" :pieces="it.pieces" :note="it.note" :lit="it.lit" />

      <RCode v-else-if="it.kind === 'code'" :code="it.code" :lang="it.lang || 'java'" :title="it.title" :highlight="it.highlight || ''" class="rt-small" />

      <!-- the routes Spring has noted -->
      <div v-else-if="it.kind === 'map'" class="rt-window mx-auto w-full max-w-xl p-4">
        <div class="mb-3 flex items-center gap-2 font-semibold"><Server class="size-5" aria-hidden="true" />{{ it.title }}</div>
        <div class="grid gap-2">
          <template v-for="(r, k) in it.rows" :key="k">
            <div v-if="r.dots" class="px-3 text-label text-fg-muted">{{ r.dots }}</div>
            <div
              v-else
              class="rt-part rt-violet rt-move grid grid-cols-[3.2rem_1fr_auto] items-center gap-3 px-3 py-3 font-mono text-label"
              :class="[r.state === 'lit' && 'rt-lit', r.state === 'faded' && 'rt-faded', r.state === 'bad' && 'rt-red']"
            >
              <span class="font-semibold">{{ r.method }}</span><span class="font-semibold"><Pieces :pieces="r.pieces" /></span><span class="text-fg-secondary">{{ r.to }}</span>
            </div>
          </template>
        </div>
        <p v-if="it.foot" class="!mb-0 mt-3 text-label text-fg-muted"><RText :text="it.foot" /></p>
      </div>

      <!-- requests and what each one gets -->
      <div v-else-if="it.kind === 'calls'" class="mx-auto grid w-full max-w-xl gap-2">
        <div v-for="(r, k) in it.rows" :key="k" class="rt-part rt-appear grid grid-cols-[1fr_auto] items-center gap-3 px-4 py-2.5" :class="ok(r.code) ? 'rt-green' : 'rt-red'" :style="{ animationDelay: `${k * 0.15}s` }">
          <span class="min-w-0 font-mono text-label"><span class="text-fg-muted">GET </span><Pieces :pieces="r.pieces" /></span>
          <span class="flex items-baseline gap-2 text-label"><b class="font-mono text-base">{{ r.code }}</b><span class="text-fg-secondary"><RText :text="r.text" /></span></span>
        </div>
      </div>

      <!-- what the method receives -->
      <div v-else-if="it.kind === 'values'" class="rt-part rt-blue mx-auto w-full max-w-xl px-4 py-3">
        <div class="mb-2 text-label font-semibold">{{ it.title }}</div>
        <div class="grid gap-1.5">
          <div v-for="(r, k) in it.rows" :key="k" class="rt-part flex flex-wrap items-baseline gap-x-3 !rounded-lg px-3 py-1.5 font-mono text-label" :class="r.c && `rt-${r.c}`">
            <span class="font-semibold">{{ r.name }}</span><span class="rt-ink font-semibold">{{ r.value }}</span><span v-if="r.note" class="ml-auto font-sans text-meta text-fg-secondary">{{ r.note }}</span>
          </div>
        </div>
      </div>

      <div v-else-if="it.kind === 'result'" class="rt-part mx-auto w-full max-w-xl px-4 py-3 text-center" :class="ok(it.code) ? 'rt-green' : 'rt-red'">
        <span class="font-mono text-xl font-bold">{{ it.code }}</span><span v-if="it.text" class="ml-3 text-label"><RText :text="it.text" /></span>
      </div>

      <RBrowser v-else-if="it.kind === 'page'" :url="it.url" lit class="mx-auto max-w-sm">
        <div class="grid gap-1 text-left">
          <component :is="e.tag === 'h1' ? 'h3' : 'p'" v-for="(e, k) in it.els" :key="k" class="!m-0" :class="e.tag === 'h1' ? '!text-2xl font-bold' : ''">{{ e.text }}</component>
        </div>
      </RBrowser>

      <div v-else-if="it.kind === 'model'" class="rt-part rt-cyan mx-auto w-full max-w-xs px-3 py-2.5 text-left">
        <div class="mb-1.5 flex items-center gap-2 text-label font-semibold"><Table2 class="size-4 rt-ink" aria-hidden="true" />Model</div>
        <div class="grid gap-1">
          <div v-for="(v, k) in it.rows" :key="k" class="rt-part rt-cyan flex items-baseline gap-2 !rounded-lg px-2 py-1 font-mono text-meta" :class="(it.lit || []).includes(k) && 'rt-lit'">
            <span class="font-semibold">{{ k }}</span><span class="ml-auto text-fg-secondary">{{ v }}</span>
          </div>
        </div>
      </div>

      <ChevronDown v-else-if="it.kind === 'down'" class="mx-auto size-6 text-fg-muted" aria-hidden="true" />

      <p v-else-if="it.kind === 'caption'" class="!mb-0 text-center text-label text-fg-secondary"><RText :text="it.text" /></p>
    </template>
  </div>
</template>
