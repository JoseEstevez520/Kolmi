import { markRaw } from 'vue'
import { Brain, Database, FileText, Globe, Image, Play, Sparkles } from '@lucide/vue'
import { iconFor } from './openui/icons.js'

// A view, region or related topic names its icon from the same fixed set OpenUI uses, with a
// quiet fallback so a missing name never breaks the screen.
const FALLBACK = markRaw(Brain)

export function exploreIcon(name) {
  return iconFor(name) || FALLBACK
}

export const SOURCE_ICONS = {
  paper: markRaw(FileText),
  web: markRaw(Globe),
  news: markRaw(Globe),
  image: markRaw(Image),
  data: markRaw(Database),
  video: markRaw(Play),
}

export function sourceIcon(kind) {
  return SOURCE_ICONS[kind] || markRaw(FileText)
}

export const fallbackIcon = markRaw(Sparkles)
