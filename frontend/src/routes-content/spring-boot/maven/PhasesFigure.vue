<script setup>
import { computed } from 'vue'
import { Archive, Check, Eraser, FlaskConical, HardDriveDownload, Languages } from '@lucide/vue'
import { PHASES } from './phases.js'

// The phases in their order. Asking for one runs all before it; clean goes apart.
const props = defineProps({ step: { type: Number, required: true } })
const icons = { compile: Languages, test: FlaskConical, package: Archive, install: HardDriveDownload }
// Which phase each step is about, and how far the run gets.
const about = computed(() => [-1, 0, 1, 2, 3, 2, -1][props.step])
const ran = computed(() => props.step === 5)
const command = computed(() => ['mvn …', 'mvn compile', 'mvn test', 'mvn package', 'mvn install', 'mvn package', 'mvn clean package'][props.step])
</script>

<template>
  <div class="grid gap-6">
    <div class="rt-appear mx-auto rounded-[14px] bg-bg-muted px-6 py-3 font-mono text-lg font-semibold" :key="command">$ {{ command }}</div>
    <div class="flex items-stretch gap-2">
      <div class="rt-part rt-red rt-move flex w-24 flex-none flex-col items-center justify-center gap-2 px-1 text-center" :class="step === 6 ? 'rt-lit' : 'rt-gone'">
        <Eraser class="size-7 rt-ink" aria-hidden="true" />
        <span class="font-mono text-label font-semibold">clean</span>
        <span class="text-meta text-fg-secondary">borra target</span>
      </div>
      <div
        v-for="(p, i) in PHASES"
        :key="p.id"
        class="rt-part rt-move relative flex h-36 flex-1 basis-0 flex-col items-center justify-center gap-2 px-1 text-center"
        :class="[
          step === 0 ? 'rt-violet' : (ran && i <= about) || (step === 6 && i <= 2) ? 'rt-green' : i === about ? 'rt-violet rt-lit' : i < about ? 'rt-violet' : 'rt-grey rt-faded',
        ]"
        :style="{ transitionDelay: ran || step === 6 ? `${i * 0.25}s` : '0s' }"
      >
        <component :is="icons[p.id]" class="size-7 rt-ink" aria-hidden="true" />
        <span class="font-mono text-label font-semibold">{{ p.label }}</span>
        <span class="text-meta text-fg-secondary">{{ p.does }}</span>
        <Check v-if="(ran && i <= about) || (step === 6 && i <= 2)" class="rt-appear absolute right-2 top-2 size-4 text-success" :style="{ animationDelay: `${i * 0.25}s` }" aria-hidden="true" />
      </div>
    </div>
  </div>
</template>
