import { markRaw } from 'vue'
import { BookOpen, Flag, Link2, MapPin, Search, ListOrdered, CircleHelp, Replace, SlidersHorizontal, Hash, Send, Play, Table2, Layout } from '@lucide/vue'
import { SpringLogo } from '../logos.js'

// The icons the data of the lesson «Datos en la dirección» names, by the lucide name in kebab-case.
export const icons = {
  'book-open': BookOpen,
  flag: Flag,
  'link-2': Link2,
  'map-pin': MapPin,
  search: Search,
  'list-ordered': ListOrdered,
  'circle-help': CircleHelp,
  replace: Replace,
  'sliders-horizontal': SlidersHorizontal,
  hash: Hash,
  send: Send,
  play: Play,
  'table-2': Table2,
  layout: Layout,
  'logo-spring': SpringLogo,
}
for (const k in icons) icons[k] = markRaw(icons[k])
