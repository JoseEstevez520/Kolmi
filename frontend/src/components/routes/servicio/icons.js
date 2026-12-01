import { markRaw } from 'vue'
import { Cog, Layout, Route } from '@lucide/vue'
import { iconFor } from '../../../lib/openui/icons.js'

// The icons the lesson «El servicio» names, by the name its data gives.
export const icons = { cog: Cog, layout: Layout, route: Route }
for (const k in icons) icons[k] = markRaw(icons[k])

export const lookup = (name) => iconFor(name) || icons[name]
