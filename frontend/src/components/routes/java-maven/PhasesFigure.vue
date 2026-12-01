<script setup>
import { computed } from 'vue'
import { Archive, Check, Eraser, FlaskConical, HardDriveDownload, Languages } from '@lucide/vue'
import { figureData } from './data.js'

// The phases in their order. Asking for one runs all before it; clean goes apart. The phases, the
// command of each step and the phase it is about come from the lesson's data.
const props = defineProps({ step: { type: Number, required: true } })
const d = computed(() => figureData('java-maven.phases'))
const icons = { compile: Languages, test: FlaskConical, package: Archive, install: HardDriveDownload }
// steps: [{ command, about: phase index or -1, ran? }]; the last one, `clean`, runs `through` phases.
const s = computed(() => d.value.steps[props.step])
const about = computed(() => s.value.about)
const ran = computed(() => !!s.value.ran)
const clean = computed(() => !!s.value.clean)
const upTo = computed(() => (s.value.through ?? -1))
const on = (i) => (ran.value && i <= about.value) || (clean.value && i <= upTo.value)
</script>

<template>
  <div class="grid gap-6">
    <div class="rt-appear mx-auto rounded-[14px] bg-bg-muted px-6 py-3 font-mono text-lg font-semibold" :key="s.command">$ {{ s.command }}</div>
    <div class="flex items-stretch gap-2">
      <div class="rt-part rt-red rt-move flex w-24 flex-none flex-col items-center justify-center gap-2 px-1 text-center" :class="clean ? 'rt-lit' : 'rt-gone'">
        <Eraser class="size-7 rt-ink" aria-hidden="true" />
        <span class="font-mono text-label font-semibold">{{ d.clean.label }}</span>
        <span class="text-meta text-fg-secondary">{{ d.clean.does }}</span>
      </div>
      <div
        v-for="(p, i) in d.phases"
        :key="p.id"
        class="rt-part rt-move relative flex h-36 flex-1 basis-0 flex-col items-center justify-center gap-2 px-1 text-center"
        :class="[
          step === 0 ? 'rt-violet' : on(i) ? 'rt-green' : i === about ? 'rt-violet rt-lit' : i < about ? 'rt-violet' : 'rt-grey rt-faded',
        ]"
        :style="{ transitionDelay: ran || clean ? `${i * 0.25}s` : '0s' }"
      >
        <component :is="icons[p.id]" class="size-7 rt-ink" aria-hidden="true" />
        <span class="font-mono text-label font-semibold">{{ p.label }}</span>
        <span class="text-meta text-fg-secondary">{{ p.does }}</span>
        <Check v-if="on(i)" class="rt-appear absolute right-2 top-2 size-4 text-success" :style="{ animationDelay: `${i * 0.25}s` }" aria-hidden="true" />
      </div>
    </div>
  </div>
</template>
