import AddressLab from '../datos-direccion/AddressLab.vue'
import AssignExercise from '../datos-direccion/AssignExercise.vue'
import Stage from '../datos-direccion/Stage.vue'
import { DdOrder, DdSort } from '../datos-direccion/exercises.js'
import { icons as lessonIcons } from '../datos-direccion/icons.js'
import { DdTile } from '../datos-direccion/Mark.js'
import { DdData, withData } from '../datos-direccion/store.js'

// The lesson «Datos en la dirección»: how it draws its scenes and how its exercises work. What it says
// (the code, the addresses, the questions) comes from the lesson's data. A figure gets its data from the
// `dd.data` node of the page, under its own name; every scene is the same stage with other steps.
const names = ['hole', 'bind', 'convert', 'query', 'required', 'choose', 'names', 'page']
export const figures = Object.fromEntries(names.map((n) => [`dd.${n}`, withData(`dd.${n}`, Stage)]))

export const components = {
  'dd.data': DdData,
  'dd.tile': DdTile,
  'dd.lab': AddressLab,
  'dd.assign': AssignExercise,
  'dd.sort': DdSort,
  'dd.order': DdOrder,
}

export const icons = lessonIcons
