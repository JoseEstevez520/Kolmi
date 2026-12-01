<script setup>
import { computed } from 'vue'
import { Check, FolderKanban, Package } from '@lucide/vue'
import { MavenLogo, SpringBootLogo } from '../logos.js'
import { figureData } from './data.js'

// What a project needs, what that needs in turn, and Maven bringing all of it. The names come from
// the lesson's data.
defineProps({ step: { type: Number, required: true } })
const d = computed(() => figureData('java-maven.dependencies'))
</script>

<template>
  <div class="grid justify-items-center gap-0">
    <div class="rt-part rt-amber flex items-center gap-2.5 px-5 py-3 font-semibold">
      <FolderKanban class="size-6 rt-ink" aria-hidden="true" />{{ d.project }}
    </div>
    <span class="h-6 w-0.5 bg-bg-inset" />
    <div class="rt-part rt-move flex items-center gap-2.5 px-5 py-3" :class="step === 3 ? 'rt-green' : 'rt-pink'">
      <SpringBootLogo class="size-6" />
      <span class="font-mono text-label font-semibold">{{ step >= 1 ? d.jar : d.library }}</span>
      <Check v-if="step === 3" class="rt-appear size-5 text-success" aria-hidden="true" />
    </div>
    <span class="rt-move h-6 w-0.5 bg-bg-inset" :class="step >= 2 ? '' : 'rt-gone'" />
    <div class="grid w-full grid-cols-3 gap-3 border-t-2 border-bg-inset pt-3 rt-move" :class="step >= 2 ? '' : 'rt-gone'">
      <div v-for="(s, i) in d.second" :key="s" class="grid justify-items-center gap-2">
        <div class="rt-part rt-move flex w-full flex-col items-center gap-1.5 px-2 py-3 text-center" :class="step === 3 ? 'rt-green' : 'rt-grey'" :style="{ transitionDelay: `${i * 0.12}s` }">
          <Package class="size-6 rt-ink" aria-hidden="true" />
          <span class="text-label font-semibold">{{ s }}</span>
        </div>
        <div class="flex gap-1.5" aria-hidden="true">
          <span v-for="n in 3" :key="n" class="rt-part rt-move grid size-9 place-items-center !rounded-xl" :class="step === 3 ? 'rt-green' : 'rt-grey'" :style="{ transitionDelay: `${(i * 3 + n) * 0.07}s` }"><Package class="size-4 rt-ink" /></span>
        </div>
      </div>
    </div>
    <div class="rt-move mt-5 flex items-center gap-2.5 font-semibold" :class="step === 3 ? '' : 'rt-gone'">
      <MavenLogo class="size-7" />{{ d.maven }}
    </div>
  </div>
</template>
