import { SpringLogo } from '../logos.js'
import { icons as lessonIcons } from '../marcas-controladores/icons.js'
import CompilerFigure from '../marcas-controladores/CompilerFigure.vue'
import ControllerFigure from '../marcas-controladores/ControllerFigure.vue'
import ControllerLab from '../marcas-controladores/ControllerLab.vue'
import FormsFigure from '../marcas-controladores/FormsFigure.vue'
import MarksFigure from '../marcas-controladores/MarksFigure.vue'
import MarksLabExercise from '../marcas-controladores/MarksLabExercise.vue'
import MatchFigure from '../marcas-controladores/MatchFigure.vue'
import PrefixFigure from '../marcas-controladores/PrefixFigure.vue'
import ReturnFigure from '../marcas-controladores/ReturnFigure.vue'
import SpringReadsFigure from '../marcas-controladores/SpringReadsFigure.vue'
import TargetsFigure from '../marcas-controladores/TargetsFigure.vue'
import ThreeInOneFigure from '../marcas-controladores/ThreeInOneFigure.vue'
import { Code, Long, Relate, Sort, Tile } from '../marcas-controladores/nodes.js'
import RouteMapExercise from '../shared/RouteMapExercise.vue'
import StatusLabExercise from '../shared/StatusLabExercise.vue'
import TraceExercise from '../shared/TraceExercise.vue'

// Lessons 6 («Anotaciones») and 8 («La ruta y el controlador»): their figures and exercises, plus the
// route map, the status lab and the trace, which any lesson about requests can use.
export const figures = {
  'mc.marks': MarksFigure,
  'mc.targets': TargetsFigure,
  'mc.forms': FormsFigure,
  'mc.compiler': CompilerFigure,
  'mc.spring-reads': SpringReadsFigure,
  'mc.three-in-one': ThreeInOneFigure,
  'mc.controller': ControllerFigure,
  'mc.match': MatchFigure,
  'mc.prefix': PrefixFigure,
  'mc.return': ReturnFigure,
}

export const components = {
  'route-map': RouteMapExercise,
  'status-lab': StatusLabExercise,
  trace: TraceExercise,
  'mc.marks-lab': MarksLabExercise,
  'mc.controller-lab': ControllerLab,
  'mc.relate': Relate,
  'mc.sort': Sort,
  'mc.code': Code,
  'mc.tile': Tile,
  'mc.long': Long,
  'mc.spring-logo': SpringLogo,
}

export const icons = lessonIcons
