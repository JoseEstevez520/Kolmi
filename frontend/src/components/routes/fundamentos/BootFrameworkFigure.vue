<script setup>
import { ChevronRight, Library, PenLine, Settings } from '@lucide/vue'

// Who calls whom: your code calls a library; a framework calls your code.
defineProps({ step: { type: Number, required: true } })
</script>

<template>
  <div>
    <div class="relative h-56">
      <!-- The library: your code on the left, calling. -->
      <div class="rt-move absolute inset-0 grid grid-cols-[1fr_9rem_1fr] items-center" :class="step === 0 ? '' : 'rt-gone'">
        <div class="rt-part rt-amber rt-lit flex h-36 flex-col items-center justify-center gap-2 text-center">
          <PenLine class="size-9 rt-ink" aria-hidden="true" /><span class="font-semibold">Tu código</span>
        </div>
        <div class="grid justify-items-center gap-1">
          <span class="text-label font-semibold">llama</span>
          <span class="flex w-full items-center px-2"><span class="h-0.5 flex-1 bg-fg" /><ChevronRight class="-ml-3 size-6" aria-hidden="true" /></span>
        </div>
        <div class="rt-part rt-blue flex h-36 flex-col items-center justify-center gap-2 text-center">
          <Library class="size-9 rt-ink" aria-hidden="true" /><span class="font-semibold">Biblioteca</span>
        </div>
      </div>

      <!-- The framework: it holds your code in a gap and decides when to run it. -->
      <div class="rt-move absolute inset-0 grid place-items-center" :class="step >= 1 ? '' : 'rt-gone'">
        <div class="rt-part rt-green flex w-full max-w-xl items-center gap-4 p-5">
          <div class="flex flex-1 flex-col items-center gap-2 text-center">
            <Settings class="size-9 rt-ink" aria-hidden="true" /><span class="font-semibold">Framework</span>
            <span class="text-label text-fg-secondary">el programa ya montado</span>
          </div>
          <div class="grid w-28 flex-none justify-items-center gap-1">
            <span class="text-label font-semibold">llama</span>
            <span class="flex w-full items-center"><span class="h-0.5 flex-1 bg-fg" /><ChevronRight class="-ml-3 size-6" aria-hidden="true" /></span>
          </div>
          <div class="flex-1 rounded-[16px] border-2 border-dashed border-fg-muted p-2">
            <div class="rt-part rt-amber rt-move flex h-24 flex-col items-center justify-center gap-1.5 text-center" :class="step === 2 ? 'rt-lit' : ''">
              <PenLine class="size-7 rt-ink" aria-hidden="true" /><span class="font-semibold">Tu código</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
