import { markRaw } from 'vue'
import {
  AlignJustify,
  ArrowDownToLine,
  ArrowLeftRight,
  ArrowRight,
  Brain,
  CircleDot,
  Clock,
  Database,
  Equal,
  FileText,
  Gauge,
  GaugeCircle,
  Globe,
  Image,
  Layers,
  Layers2,
  Lightbulb,
  Link,
  Minus,
  Palette,
  Play,
  Plus,
  Puzzle,
  Rabbit,
  Sparkles,
  Turtle,
  Type,
  Wrench,
  Zap,
} from '@lucide/vue'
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

// The neutral mark for a value the backend adds later: the label still says what it is.
export const NEUTRAL_ICON = markRaw(CircleDot)

export const AXIS_ICONS = {
  visual: markRaw(Palette),
  depth: markRaw(Layers),
  density: markRaw(AlignJustify),
  pace: markRaw(Gauge),
}

const ASK_ICONS = {
  visual: { text: markRaw(Type), visual: markRaw(Image) },
  depth: {
    overview: markRaw(Layers),
    balanced: markRaw(Layers2),
    deep: markRaw(ArrowDownToLine),
  },
  density: {
    concise: markRaw(Minus),
    balanced: markRaw(Equal),
    rich: markRaw(Plus),
  },
  pace: {
    calm: markRaw(Turtle),
    steady: markRaw(GaugeCircle),
    fast: markRaw(Rabbit),
  },
}

function askValueKey(axis, value) {
  if (axis === 'visual') {
    if (value === true || value === 'true' || value === 'visual') return 'visual'
    if (value === false || value === 'false' || value === 'text') return 'text'
    return null
  }
  if (value === null || value === undefined) return null
  return String(value).trim().toLowerCase() || null
}

// The small glyph that says what a row of choices is about.
export function axisIcon(axis) {
  return AXIS_ICONS[String(axis || '').trim().toLowerCase()] || NEUTRAL_ICON
}

// One ask/setup option's glyph, by the backend's axis and value. Unknown stays neutral; the
// label travels in the tooltip and aria-label.
export function askOptionIcon(axis, value) {
  const key = askValueKey(String(axis || '').trim().toLowerCase(), value)
  if (!key) return NEUTRAL_ICON
  return ASK_ICONS[String(axis).trim().toLowerCase()]?.[key] || NEUTRAL_ICON
}

export const RELATION_ICONS = {
  part_of: markRaw(Puzzle),
  leads_to: markRaw(ArrowRight),
  causes: markRaw(Zap),
  example_of: markRaw(Lightbulb),
  contrasts: markRaw(ArrowLeftRight),
  precedes: markRaw(Clock),
  used_in: markRaw(Wrench),
  related: markRaw(Link),
}

export function relationIcon(relation) {
  return RELATION_ICONS[String(relation || '').trim().toLowerCase()] || NEUTRAL_ICON
}
