<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Check, File, Folder } from '@lucide/vue'
import { useGate, useSolution } from '../reader.js'
import { treeSolution } from '../solutions.js'
import { useDrag } from '../drag.js'
import RText from '../RText.vue'
import RWhy from '../RWhy.vue'

// Where does it go? One file at a time, and the project's folders: drag the file onto one, or tap it.
const props = defineProps({
  files: { type: Array, required: true }, // [{ name, about?, answer: folder id, why }]
  tree: { type: Array, required: true }, // [{ id, name, depth, kind, group? }]: `group` only holds the others
})
const { t } = useI18n()
const gate = useGate()
const folders = computed(() => props.tree.filter((n) => n.kind === 'folder'))
const at = ref(0)
const wrong = ref('')
const placed = ref([]) // [{ name, answer }]
const file = computed(() => props.files[at.value])
useSolution(() => treeSolution(props))
const done = computed(() => placed.value.length === props.files.length)

function pick(id) {
  if (done.value || drag.swallowClick()) return
  if (id !== file.value.answer) {
    wrong.value = id
    return gate.wrong()
  }
  wrong.value = ''
  placed.value = [...placed.value, { name: file.value.name, answer: id }]
  gate.setCount(placed.value.length)
  if (at.value < props.files.length - 1) at.value += 1
}
const drag = useDrag({ onDrop: (_, target) => target?.startsWith('folder:') && pick(target.slice(7)) })
const inside = (id) => placed.value.filter((p) => p.answer === id)
</script>

<template>
  <div data-exercise="tree">
    <div v-if="!done" :key="at" class="rt-appear mb-2.5 flex flex-wrap items-center gap-x-3 gap-y-1">
      <span
        class="rt-drag inline-flex items-center gap-2 rounded-xl bg-fg px-3 py-1.5 font-mono text-label font-semibold text-bg"
        :class="drag.is('file') && 'rt-lift'"
        :style="drag.style('file')"
        :data-dragging="drag.is('file') || undefined"
        data-file
        @pointerdown="drag.begin($event, 'file')"
      ><File class="size-4" aria-hidden="true" />{{ file.name }}</span>
      <span v-if="file.about" class="text-label text-fg-secondary"><RText :text="file.about" /></span>
    </div>
    <div class="rounded-[14px] bg-bg p-2 font-mono text-label">
      <template v-for="n in folders" :key="n.id">
        <!-- A folder that only holds the others: nothing goes straight into it. -->
        <div v-if="n.group" class="flex items-center gap-2 py-1 text-fg-muted" :style="{ paddingLeft: `${n.depth * 1.1 + 0.5}rem` }"><Folder class="size-4 flex-none" aria-hidden="true" />{{ n.name }}</div>
        <button
          v-else
          type="button"
          :data-folder="n.id"
          class="flex w-full items-center gap-2 rounded-lg py-1 pr-2 text-left hover:bg-bg-muted focus-visible:outline-2 focus-visible:outline-fg"
          :data-drop="`folder:${n.id}`"
          :class="[wrong === n.id ? 'rt-shake !bg-danger/15' : '', drag.over(`folder:${n.id}`) && '!bg-bg-inset']"
          :style="{ paddingLeft: `${n.depth * 1.1 + 0.5}rem` }"
          @click="pick(n.id)"
        >
          <Folder class="size-4 flex-none text-fg-muted" aria-hidden="true" />{{ n.name }}
        </button>
        <div v-for="f in inside(n.id)" :key="f.name" class="rt-appear flex items-center gap-2 rounded-lg bg-success/15 py-0.5" :style="{ paddingLeft: `${(n.depth + 1) * 1.1 + 0.5}rem` }">
          <Check class="size-3.5 flex-none text-success" aria-hidden="true" />{{ f.name }}
        </div>
      </template>
    </div>
    <div v-if="wrong" :key="`${at}-${wrong}`" class="mt-2.5 flex flex-wrap items-center gap-x-3 gap-y-2 text-label text-danger" role="status">
      {{ t('routes.reader.notThat') }}
      <RWhy :text="file.why" />
    </div>
  </div>
</template>
