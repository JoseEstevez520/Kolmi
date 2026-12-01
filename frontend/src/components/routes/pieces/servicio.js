import PlanExercise from '../servicio/PlanExercise.vue'
import { icons as lessonIcons } from '../servicio/icons.js'
import { Order, Sort, Tile } from '../servicio/nodes.js'

// Lesson 11 («El servicio»). Its scenes are sandbox pieces kept in the data; what lives here is the
// exercise that takes a statement to a plan, and the wrappers that look icons up by name.
export const figures = {}

export const components = {
  'sv.plan': PlanExercise,
  'sv.sort': Sort,
  'sv.order': Order,
  'sv.tile': Tile,
}

export const icons = lessonIcons
