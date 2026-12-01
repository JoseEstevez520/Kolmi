import { markRaw } from 'vue'
import { Languages, Library } from '@lucide/vue'
import { iconFor as shared } from '../../lib/openui/icons.js'

// The icons a lesson's data can name: the app's own list, a few the reader needs, and the ones each
// file in pieces/ adds under `icons` (name -> lucide component).
const EXTRA = { languages: markRaw(Languages), library: markRaw(Library) }
for (const mod of Object.values(import.meta.glob('./pieces/*.js', { eager: true }))) {
  for (const [name, icon] of Object.entries(mod.icons || {})) EXTRA[name] = markRaw(icon)
}

export const routeIcon = (name) => shared(name) || EXTRA[name]
