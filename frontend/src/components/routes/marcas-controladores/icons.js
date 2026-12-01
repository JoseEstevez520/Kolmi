import { markRaw } from 'vue'
import { AtSign, Blocks, CircleHelp, Compass, FileCheck, Flag, Languages, Layout, Link2, Map, SquareDashedMousePointer, Stethoscope } from '@lucide/vue'
import { iconFor } from '../../../lib/openui/icons.js'
import { SpringLogo } from '../logos.js'

// The icons the lessons 6 and 8 name, by the name their data gives.
export const icons = {
  'at-sign': AtSign,
  blocks: Blocks,
  'circle-help': CircleHelp,
  compass: Compass,
  'file-check': FileCheck,
  flag: Flag,
  languages: Languages,
  layout: Layout,
  'link-2': Link2,
  map: Map,
  'square-dashed-mouse-pointer': SquareDashedMousePointer,
  stethoscope: Stethoscope,
  spring: SpringLogo,
}
for (const k in icons) icons[k] = markRaw(icons[k])

export const lookup = (name) => iconFor(name) || icons[name]
