<script setup>
import { reactive, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { Button, StatusText, TagsInput, ToggleGroup, ToggleGroupItem, Tooltip } from 'elastic-ui'
import { Check, Lightbulb, X } from '@lucide/vue'
import { DEFAULT_PREFS } from '../../lib/explore.js'
import { askOptionIcon, axisIcon } from '../../lib/explore-icons.js'

// The light setup: first time before a topic starts, and again from the profile button to
// change it. Four quick icon choices, all saved by the screen with explore_prefs; skip leaves
// the defaults and starts.
const props = defineProps({
  open: { type: Boolean, default: false },
  prefs: { type: Object, default: () => ({}) },
  first: { type: Boolean, default: false },
  saving: { type: Boolean, default: false },
  error: { type: String, default: '' },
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

const FORMATS = ['text', 'visual']
const DEPTHS = ['overview', 'balanced', 'deep']
const DENSITIES = ['concise', 'balanced', 'rich']
const PACES = ['calm', 'steady', 'fast']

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
    draft.pace = PACES.includes(source.pace) ? source.pace : DEFAULT_PREFS.pace
    draft.known = Array.isArray(source.known) ? [...source.known] : []
  },
  { immediate: true },
)

const optionLabel = (option) => t(`explore.setup.${option}`)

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
      <div class="mx-auto flex min-h-full w-full max-w-2xl flex-col justify-center gap-8 px-6 py-12">
        <h2 class="m-0 text-display text-fg">{{ t('explore.setup.title') }}</h2>

        <div class="flex items-center gap-3">
          <span class="flex size-8 shrink-0 items-center justify-center text-fg-muted" :title="t('explore.setup.format')">
            <component :is="axisIcon('visual')" class="size-4" :stroke-width="1.6" aria-hidden="true" />
          </span>
          <ToggleGroup v-model="draft.format" type="single" :aria-label="t('explore.setup.format')" class="self-start">
            <ToggleGroupItem
              v-for="option in FORMATS"
              :key="option"
              :value="option"
              :aria-label="optionLabel(option)"
              class="size-9 p-0"
            >
              <Tooltip :content="optionLabel(option)">
                <span class="inline-flex size-full items-center justify-center" aria-hidden="true">
                  <component :is="askOptionIcon('visual', option)" class="size-4" :stroke-width="1.6" />
                </span>
              </Tooltip>
            </ToggleGroupItem>
          </ToggleGroup>
        </div>

        <div class="flex items-center gap-3">
          <span class="flex size-8 shrink-0 items-center justify-center text-fg-muted" :title="t('explore.setup.depth')">
            <component :is="axisIcon('depth')" class="size-4" :stroke-width="1.6" aria-hidden="true" />
          </span>
          <ToggleGroup v-model="draft.depth" type="single" :aria-label="t('explore.setup.depth')" class="self-start">
            <ToggleGroupItem
              v-for="option in DEPTHS"
              :key="option"
              :value="option"
              :aria-label="optionLabel(option)"
              class="size-9 p-0"
            >
              <Tooltip :content="optionLabel(option)">
                <span class="inline-flex size-full items-center justify-center" aria-hidden="true">
                  <component :is="askOptionIcon('depth', option)" class="size-4" :stroke-width="1.6" />
                </span>
              </Tooltip>
            </ToggleGroupItem>
          </ToggleGroup>
        </div>

        <div class="flex items-center gap-3">
          <span class="flex size-8 shrink-0 items-center justify-center text-fg-muted" :title="t('explore.setup.density')">
            <component :is="axisIcon('density')" class="size-4" :stroke-width="1.6" aria-hidden="true" />
          </span>
          <ToggleGroup v-model="draft.density" type="single" :aria-label="t('explore.setup.density')" class="self-start">
            <ToggleGroupItem
              v-for="option in DENSITIES"
              :key="option"
              :value="option"
              :aria-label="optionLabel(option)"
              class="size-9 p-0"
            >
              <Tooltip :content="optionLabel(option)">
                <span class="inline-flex size-full items-center justify-center" aria-hidden="true">
                  <component :is="askOptionIcon('density', option)" class="size-4" :stroke-width="1.6" />
                </span>
              </Tooltip>
            </ToggleGroupItem>
          </ToggleGroup>
        </div>

        <div v-if="first" class="flex items-start gap-3">
          <span class="mt-0.5 flex size-8 shrink-0 items-center justify-center text-fg-muted" :title="t('explore.setup.known')">
            <Lightbulb class="size-4" :stroke-width="1.6" aria-hidden="true" />
          </span>
          <TagsInput
            v-model="draft.known"
            class="min-w-0 flex-1"
            :placeholder="t('explore.setup.knownPlaceholder')"
            :aria-label="t('explore.setup.known')"
            :remove-label="t('explore.setup.removeKnown')"
          />
        </div>

        <div class="flex items-center gap-3">
          <span class="flex size-8 shrink-0 items-center justify-center text-fg-muted" :title="t('explore.setup.pace')">
            <component :is="axisIcon('pace')" class="size-4" :stroke-width="1.6" aria-hidden="true" />
          </span>
          <ToggleGroup v-model="draft.pace" type="single" :aria-label="t('explore.setup.pace')" class="self-start">
            <ToggleGroupItem
              v-for="option in PACES"
              :key="option"
              :value="option"
              :aria-label="optionLabel(option)"
              class="size-9 p-0"
            >
              <Tooltip :content="optionLabel(option)">
                <span class="inline-flex size-full items-center justify-center" aria-hidden="true">
                  <component :is="askOptionIcon('pace', option)" class="size-4" :stroke-width="1.6" />
                </span>
              </Tooltip>
            </ToggleGroupItem>
          </ToggleGroup>
        </div>

        <StatusText v-if="error" :text="error" error class="text-label" />
        <div class="flex items-center gap-2 pt-2">
          <Button variant="solid" size="lg" :icon="Check" :loading="saving" :disabled="saving" @click="save">
            {{ first ? t('explore.setup.start') : t('explore.setup.save') }}
          </Button>
          <Button variant="ghost" size="lg" :icon="X" :disabled="saving" @click="emit('skip')">
            {{ first ? t('explore.setup.skip') : t('explore.setup.close') }}
          </Button>
        </div>
      </div>
    </div>
  </Transition>
</template>
