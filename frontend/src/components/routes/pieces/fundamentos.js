import { h } from 'vue'
import RelateExercise from '../RelateExercise.vue'
import OrderExercise from '../OrderExercise.vue'
import SortExercise from '../SortExercise.vue'
import BootByHandFigure from '../fundamentos/BootByHandFigure.vue'
import BootFrameworkFigure from '../fundamentos/BootFrameworkFigure.vue'
import BootRunFigure from '../fundamentos/BootRunFigure.vue'
import BootSetupFigure from '../fundamentos/BootSetupFigure.vue'
import BootSpringFigure from '../fundamentos/BootSpringFigure.vue'
import Build from '../fundamentos/Build.vue'
import CompileLab from '../fundamentos/CompileLab.vue'
import Live from '../fundamentos/Live.vue'
import Logo from '../fundamentos/Logo.vue'
import Port from '../fundamentos/Port.vue'
import Tile from '../fundamentos/Tile.vue'
import TryApp from '../fundamentos/TryApp.vue'
import UrlParts from '../fundamentos/UrlParts.vue'
import WebClientServerFigure from '../fundamentos/WebClientServerFigure.vue'
import WebMessagesFigure from '../fundamentos/WebMessagesFigure.vue'
import WebRouterFigure from '../fundamentos/WebRouterFigure.vue'
import WebUrlFigure from '../fundamentos/WebUrlFigure.vue'
import { icon } from '../fundamentos/icons.js'
import { icons } from '../fundamentos/iconset.js'

// Pieces of the first lessons of «Spring Boot»: a program and how it runs (java), what a web
// application does (web) and why Boot exists (boot). The exercises that show icons name them in the
// data; the wrappers turn each name into the icon before handing it to the exercise.
const named = (Base, fields) => (props) => {
  const next = { ...props }
  for (const [list, keys] of Object.entries(fields)) next[list] = (props[list] || []).map((item) => ({ ...item, ...Object.fromEntries(keys.map((k) => [k, item[k] && icon(item[k])])) }))
  return h(Base, next)
}

export const figures = {
  'web.client-server': WebClientServerFigure,
  'web.url': WebUrlFigure,
  'web.messages': WebMessagesFigure,
  'web.router': WebRouterFigure,
  'boot.by-hand': BootByHandFigure,
  'boot.framework': BootFrameworkFigure,
  'boot.spring': BootSpringFigure,
  'boot.setup': (props) => h(BootSetupFigure, { focus: props.step - 1 }),
  'boot.setup-solved': (props) => h(BootSetupFigure, { solved: props.step, focus: props.step - 1 }),
  'boot.run': BootRunFigure,
}

export const components = {
  'fundamentos.relate': named(RelateExercise, { pairs: ['icon'] }),
  'fundamentos.order': named(OrderExercise, { steps: ['icon'] }),
  'fundamentos.sort': named(SortExercise, { choices: ['icon'] }),
  'fundamentos.compile-lab': CompileLab,
  'fundamentos.url-parts': UrlParts,
  'fundamentos.try-app': TryApp,
  'fundamentos.live': Live,
  'fundamentos.build': Build,
  'fundamentos.port': Port,
  'fundamentos.tile': Tile,
  'fundamentos.logo': Logo,
}

export { icons }
