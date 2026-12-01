import { markRaw } from 'vue'
import { Languages, Library } from '@lucide/vue'
import { iconFor as shared } from '../../lib/openui/icons.js'

// The icons a lesson's data can name: the app's own list plus a few the reader needs.
const EXTRA = { languages: markRaw(Languages), library: markRaw(Library) }

export const routeIcon = (name) => shared(name) || EXTRA[name]
