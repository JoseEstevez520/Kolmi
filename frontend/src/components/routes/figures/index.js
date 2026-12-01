import FirstProgramFigure from './FirstProgramFigure.vue'
import PipelineFigure from './PipelineFigure.vue'
import ProgramFigure from './ProgramFigure.vue'
import TranslateFigure from './TranslateFigure.vue'

// The animated figures a scene can show, by the name a lesson's data gives them. A figure is how
// something is drawn; what the lesson says about it is in the data.
export const FIGURES = {
  'java.program': ProgramFigure,
  'java.translate': TranslateFigure,
  'java.pipeline': PipelineFigure,
  'java.first-program': FirstProgramFigure,
}
