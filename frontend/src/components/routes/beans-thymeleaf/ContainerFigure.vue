<script setup>
import { Box, Package } from '@lucide/vue'

// The container, and the classes that become beans in it: the marked ones, with a name each and a
// single object that everyone who asks for it gets. Its data:
// { classes: [{ name, mark, bean, marked, shared? }], sharedTag (what the shared bean shows at the
//   last step), asks: [what each of the two who ask says, the id between them], beanWord, unmarked }
const props = defineProps({ step: { type: Number, required: true }, data: { type: Object, required: true } })
const inside = (c) => c.marked && props.step >= 2
const marked = () => props.data.classes.filter((x) => x.marked)
</script>

<template>
  <div class="grid items-stretch gap-4 md:grid-cols-[1fr_1.15fr]">
    <div class="grid content-center gap-2.5">
      <div
        v-for="c in data.classes"
        :key="c.name"
        class="rt-part rt-move flex items-center gap-3 px-4 py-3"
        :class="[c.marked ? 'rt-amber' : 'rt-grey !border-2 !border-dashed !border-bg-inset !bg-transparent', step >= 2 && c.marked && 'rt-faded']"
      >
        <Package class="size-5 flex-none rt-ink" aria-hidden="true" />
        <span class="font-mono font-semibold">{{ c.name }}</span>
        <span class="ml-auto font-mono text-label" :class="c.marked ? 'font-semibold rt-ink' : 'text-fg-muted'">{{ c.marked ? c.mark : data.unmarked }}</span>
      </div>
    </div>
    <div class="rt-part rt-green rt-move relative flex min-h-64 flex-col gap-3 px-4 py-4" :class="step >= 1 ? '' : 'rt-faded'">
      <div class="flex items-center gap-2 font-semibold"><Box class="size-5 rt-ink" aria-hidden="true" />{{ data.container }}</div>
      <div class="grid content-start gap-2.5">
        <div
          v-for="c in marked()"
          :key="c.name"
          class="rt-part rt-cyan rt-move flex items-center gap-2 !rounded-xl px-3 py-2.5"
          :class="inside(c) ? '' : 'rt-gone'"
        >
          <span class="rt-appear font-mono font-semibold" :key="step >= 3">{{ step >= 3 ? c.bean : c.name }}</span>
          <span class="ml-auto font-mono text-meta text-fg-muted">{{ step >= 4 && c.shared ? data.sharedTag : step >= 2 ? data.beanWord : '' }}</span>
        </div>
      </div>
      <!-- Step 4: two who ask, one object. -->
      <div class="rt-move mt-auto flex items-center justify-around gap-2 text-label" :class="step === 4 ? '' : 'rt-gone'">
        <span class="rt-part rt-violet !rounded-xl px-3 py-1.5 font-mono">{{ data.asks[0] }}</span>
        <span class="font-mono font-semibold">{{ data.asks[1] }}</span>
        <span class="rt-part rt-violet !rounded-xl px-3 py-1.5 font-mono">{{ data.asks[2] }}</span>
      </div>
    </div>
  </div>
</template>
