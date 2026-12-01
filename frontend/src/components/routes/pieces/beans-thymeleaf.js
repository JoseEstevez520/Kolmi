import { icons } from '../beans-thymeleaf/icons.js'
import ContainerFigure from '../beans-thymeleaf/ContainerFigure.vue'
import ContainerLab from '../beans-thymeleaf/ContainerLab.vue'
import FailFigure from '../beans-thymeleaf/FailFigure.vue'
import FormsFigure from '../beans-thymeleaf/FormsFigure.vue'
import FragmentFigure from '../beans-thymeleaf/FragmentFigure.vue'
import InjectionFigure from '../beans-thymeleaf/InjectionFigure.vue'
import LinkFigure from '../beans-thymeleaf/LinkFigure.vue'
import ModelFigure from '../beans-thymeleaf/ModelFigure.vue'
import PageFigure from '../beans-thymeleaf/PageFigure.vue'
import PagePickExercise from '../beans-thymeleaf/PagePickExercise.vue'
import Roles from '../beans-thymeleaf/Roles.vue'
import TemplateLab from '../beans-thymeleaf/TemplateLab.vue'
import TrioScene from '../beans-thymeleaf/TrioScene.vue'
import WiringFigure from '../beans-thymeleaf/WiringFigure.vue'
import { BtMark } from '../beans-thymeleaf/Mark.js'
import { BtOrder, BtPredict, BtRelate, BtSort } from '../beans-thymeleaf/exercises.js'
import { BtData, withData } from '../beans-thymeleaf/store.js'

// The pieces of the lessons «Inyección de dependencias y beans» and «Thymeleaf y el Model»: how
// their figures and exercises are drawn and how they work. What they say comes from the data.
// A figure gets its data from the `bt.data` node of the page, under its own name.
export const figures = {
  'bt.wiring': withData('bt.wiring', WiringFigure),
  'bt.container': withData('bt.container', ContainerFigure),
  'bt.injection': withData('bt.injection', InjectionFigure),
  'bt.fail': withData('bt.fail', FailFigure),
  'bt.forms': withData('bt.forms', FormsFigure),
  'bt.page': withData('bt.page', PageFigure),
  'bt.model': withData('bt.model', ModelFigure),
  'bt.arrive': withData('bt.arrive', ModelFigure, { from: 4 }, 'bt.model'),
  'bt.missing': withData('bt.missing', TrioScene),
  'bt.show': withData('bt.show', TrioScene),
  'bt.each': withData('bt.each', TrioScene),
  'bt.link': withData('bt.link', LinkFigure),
  'bt.fragment': withData('bt.fragment', FragmentFigure),
}

export const components = {
  'bt.data': BtData,
  'bt.mark': BtMark,
  'bt.roles': Roles,
  'bt.relate': BtRelate,
  'bt.sort': BtSort,
  'bt.order': BtOrder,
  'bt.predict': BtPredict,
  'bt.container-lab': ContainerLab,
  'bt.template-lab': TemplateLab,
  'bt.page-pick': PagePickExercise,
}

export { icons }
