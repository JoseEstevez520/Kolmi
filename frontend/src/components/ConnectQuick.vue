<script setup>
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { Button, CodeBlock, Logo, StatusText, Tooltip } from 'elastic-ui'
import { Check } from '@lucide/vue'
import { siClaude, siGooglegemini } from 'simple-icons'
import openaiLogo from '../assets/logos/openai.svg'
import { connection, loadConnection } from '../lib/mcpConnection.js'
import { CHAT_APPS } from '../lib/mcp-clients.js'

// One click per chat app: Claude, ChatGPT and Gemini take the address in their custom connector
// dialog, so the click copies it and opens their page, and the app signs the person in over OAuth.
// Without OAuth on the class they can't connect, so nothing is offered here (Settings still has the
// token flow for the command-line agents and the editors).
const emit = defineEmits(['connected'])
const { t } = useI18n()

const CLIENTS = [
  { id: 'chatgpt', src: openaiLogo },
  { id: 'claude', icon: siClaude },
  { id: 'gemini', icon: siGooglegemini },
]

const items = computed(() => (connection.value?.oauth ? CLIENTS : []))
const busy = ref('')
const done = ref(new Set())
const error = ref('')
// The chat app whose address is on show, to copy again.
const shown = ref('')

async function connect(client) {
  error.value = ''
  busy.value = client.id
  try {
    const { url } = connection.value
    shown.value = client.id
    navigator.clipboard?.writeText(url).catch(() => {})
    window.open(CHAT_APPS[client.id], '_blank', 'noopener')
    done.value = new Set([...done.value, client.id])
    emit('connected', client.id)
  } catch (e) {
    error.value = e.message || t('common.somethingWrongLong')
  } finally {
    busy.value = ''
  }
}

onMounted(loadConnection)
</script>

<template>
  <div v-if="items.length" class="flex flex-col gap-3">
    <div class="flex items-center gap-2">
      <Tooltip v-for="client in items" :key="client.id" :content="t(`settings.connect.apps.${client.id}`)">
        <Button
          variant="ghost"
          size="icon"
          :loading="busy === client.id"
          :aria-label="t(`settings.connect.apps.${client.id}`)"
          @click="connect(client)"
        >
          <Check v-if="done.has(client.id) && busy !== client.id" class="size-5" aria-hidden="true" />
          <Logo v-else-if="client.icon" :icon="client.icon" alt="" mono />
          <Logo v-else :src="client.src" alt="" mono />
        </Button>
      </Tooltip>
    </div>
    <CodeBlock v-if="shown" wrap :code="connection.url" />
    <StatusText v-if="error" :text="error" error />
  </div>
</template>
