<script setup>
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import RText from './RText.vue'

// «Why?»: the reason stays closed until it is asked for.
const props = defineProps({ text: { type: String, default: '' } })
const { t } = useI18n()
const open = ref(false)
watch(() => props.text, () => (open.value = false))
</script>

<template>
  <template v-if="text">
    <button type="button" class="text-fg-secondary underline underline-offset-2 hover:text-fg" :aria-expanded="open" @click="open = !open">{{ t('routes.reader.why') }}</button>
    <span v-if="open" class="rt-appear basis-full text-fg-secondary"><RText :text="text" /></span>
  </template>
</template>
