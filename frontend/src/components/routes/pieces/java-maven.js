import ClassFigure from '../java-maven/ClassFigure.vue'
import ConstructorFigure from '../java-maven/ConstructorFigure.vue'
import DependenciesFigure from '../java-maven/DependenciesFigure.vue'
import DependencyFigure from '../java-maven/DependencyFigure.vue'
import DesignExercise from '../java-maven/DesignExercise.vue'
import InterfaceFigure from '../java-maven/InterfaceFigure.vue'
import MavenLabExercise from '../java-maven/MavenLabExercise.vue'
import MethodFigure from '../java-maven/MethodFigure.vue'
import ObjectFigure from '../java-maven/ObjectFigure.vue'
import PhasesFigure from '../java-maven/PhasesFigure.vue'
import PomFigure from '../java-maven/PomFigure.vue'
import RepositoryFigure from '../java-maven/RepositoryFigure.vue'
import SwapFigure from '../java-maven/SwapFigure.vue'
import TreeExercise from '../java-maven/TreeExercise.vue'
import TreeFigure from '../java-maven/TreeFigure.vue'
import WaysPlayer from '../java-maven/WaysPlayer.vue'
import { ICONS } from '../java-maven/icons.js'
import { Data, Logo, Long, Order, Pieces, Relate, Sort, Tile } from '../java-maven/nodes.js'

// The Java and Maven lessons: how their figures and exercises are drawn. What they draw and say
// comes from the lessons' data: a scene's figure reads its part of what a `java-maven.data` node
// carries.
export const figures = {
  'java-maven.class': ClassFigure,
  'java-maven.object': ObjectFigure,
  'java-maven.method': MethodFigure,
  'java-maven.constructor': ConstructorFigure,
  'java-maven.dependency': DependencyFigure,
  'java-maven.interface': InterfaceFigure,
  'java-maven.dependencies': DependenciesFigure,
  'java-maven.pom': PomFigure,
  'java-maven.repository': RepositoryFigure,
  'java-maven.tree': TreeFigure,
  'java-maven.phases': PhasesFigure,
}

export const components = {
  'java-maven.data': Data,
  'java-maven.logo': Logo,
  'java-maven.pieces': Pieces,
  'java-maven.tile': Tile,
  'java-maven.relate': Relate,
  'java-maven.sort': Sort,
  'java-maven.order': Order,
  'java-maven.design': DesignExercise,
  'java-maven.swap': SwapFigure,
  'java-maven.tree-exercise': TreeExercise,
  'java-maven.lab': MavenLabExercise,
  'java-maven.ways': WaysPlayer,
  'java-maven.long': Long,
}

export const icons = ICONS
