<script setup>
import { reactive, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { Button, RadioGroup, RadioGroupItem, TagsInput } from 'elastic-ui'
import { Check, X } from '@lucide/vue'
import { DEFAULT_PREFS } from '../../lib/explore.js'

// The light setup: first time before a topic starts, and again from the profile button to
// change it. Four quick choices, all saved by the screen with explore_prefs; skip leaves the
// defaults and starts.
const props = defineProps({
  open: { type: Boolean, default: false },
  prefs: { type: Object, default: () => ({}) },
  first: { type: Boolean, default: false },
})
const emit = defineEmits(['save', 'skip'])
const { t } = useI18n()

const draft = reactive({
  format: 'visual',
  depth: DEFAULT_PREFS.depth,
  density: DEFAULT_PREFS.density,
  pace: DEFAULT_PREFS.pace,
  known: [],
})

const DEPTHS = ['overview', 'balanced', 'deep']
const DENSITIES = ['concise', 'balanced', 'rich']

watch(
  () => props.open,
  (open) => {
    if (!open) return
    const source = { ...DEFAULT_PREFS, ...(props.prefs || {}) }
    const visual = typeof source.visual === 'boolean' ? source.visual : source.format !== 'text' && source.fmt !== 'text'
    draft.format = visual ? 'visual' : 'text'
    const legacyDepth = { 1: 'overview', 2: 'balanced', 3: 'deep' }[Number(source.depth)]
    draft.depth = DEPTHS.includes(source.depth) ? source.depth : legacyDepth || DEFAULT_PREFS.depth
    draft.density = DENSITIES.includes(source.density) ? source.density : DEFAULT_PREFS.density
    draft.pace = ['calm', 'steady', 'fast'].includes(source.pace) ? source.pace : DEFAULT_PREFS.pace
    draft.known = Array.isArray(source.known) ? [...source.known] : []
  },
  { immediate: true },
)

function save() {
  emit('save', {
    visual: draft.format === 'visual',
    depth: draft.depth,
    density: draft.density,
    pace: draft.pace,
    known: draft.known.map((item) => String(item).trim()).filter(Boolean),
  })
}
</script>

<template>
  <Transition
    enter-active-class="transition duration-200 ease-out motion-reduce:transition-none"
    enter-from-class="opacity-0 translate-y-2"
    leave-active-class="transition duration-150 ease-in motion-reduce:transition-none"
    leave-to-class="opacity-0 translate-y-2"
  >
    <div
      v-if="open"
      class="fixed inset-0 z-[70] overflow-y-auto bg-bg"
      role="dialog"
      aria-modal="true"
      :aria-label="t('explore.setup.title')"
    >
      <div class="mx-auto flex min-h-full w-full max-w-2xl flex-col justify-center gap-9 px-6 py-12">
        <h2 class="m-0 text-display text-fg">{{ t('explore.setup.title') }}</h2>

        <section class="flex flex-col gap-2">
          <span class="text-label text-fg-muted">{{ t('explore.setup.format') }}</span>
          <RadioGroup v-model="draft.format" row :label="t('explore.setup.format')">
            <RadioGroupItem value="text">{{ t('explore.setup.text') }}</RadioGroupItem>
            <RadioGroupItem value="visual">{{ t('explore.setup.visual') }}</RadioGroupItem>
          </RadioGroup>
        </section>

        <section class="flex flex-col gap-2">
          <span class="text-label text-fg-muted">{{ t('explore.setup.depth') }}</span>
          <RadioGroup v-model="draft.depth" row :label="t('explore.setup.depth')">
            <RadioGroupItem value="overview">{{ t('explore.setup.overview') }}</RadioGroupItem>
            <RadioGroupItem value="balanced">{{ t('explore.setup.balanced') }}</RadioGroupItem>
            <RadioGroupItem value="deep">{{ t('explore.setup.deep') }}</RadioGroupItem>
          </RadioGroup>
        </section>

        <section class="flex flex-col gap-2">
          <span class="text-label text-fg-muted">{{ t('explore.setup.density') }}</span>
          <RadioGroup v-model="draft.density" row :label="t('explore.setup.density')">
            <RadioGroupItem value="concise">{{ t('explore.setup.concise') }}</RadioGroupItem>
            <RadioGroupItem value="balanced">{{ t('explore.setup.balanced') }}</RadioGroupItem>
            <RadioGroupItem value="rich">{{ t('explore.setup.rich') }}</RadioGroupItem>
          </RadioGroup>
        </section>

        <section v-if="first" class="flex flex-col gap-2">
          <span class="text-label text-fg-muted">{{ t('explore.setup.known') }}</span>
          <TagsInput
            v-model="draft.known"
            :placeholder="t('explore.setup.knownPlaceholder')"
            :aria-label="t('explore.setup.known')"
            :remove-label="t('explore.setup.removeKnown')"
          />
        </section>

        <section class="flex flex-col gap-2">
          <span class="text-label text-fg-muted">{{ t('explore.setup.pace') }}</span>
          <RadioGroup v-model="draft.pace" row :label="t('explore.setup.pace')">
            <RadioGroupItem value="calm">{{ t('explore.setup.calm') }}</RadioGroupItem>
            <RadioGroupItem value="steady">{{ t('explore.setup.steady') }}</RadioGroupItem>
            <RadioGroupItem value="fast">{{ t('explore.setup.fast') }}</RadioGroupItem>
          </RadioGroup>
        </section>

        <div class="flex items-center gap-2 pt-2">
          <Button variant="solid" size="lg" :icon="Check" @click="save">
            {{ first ? t('explore.setup.start') : t('explore.setup.save') }}
          </Button>
          <Button variant="ghost" size="lg" :icon="X" @click="emit('skip')">
            {{ first ? t('explore.setup.skip') : t('explore.setup.close') }}
          </Button>
        </div>
      </div>
    </div>
  </Transition>
</template>
