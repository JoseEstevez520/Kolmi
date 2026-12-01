<script setup>
import { BookOpen, CircleHelp, Link2, Search } from '@lucide/vue'
import RBlock from '../../../components/routes/RBlock.vue'
import RNext from '../../../components/routes/RNext.vue'
import RScene from '../../../components/routes/RScene.vue'
import RText from '../../../components/routes/RText.vue'
import QuizExercise from '../../../components/routes/QuizExercise.vue'
import PredictExercise from '../../../components/routes/PredictExercise.vue'
import ControllerFigure from './ControllerFigure.vue'
import MatchFigure from './MatchFigure.vue'
import PrefixFigure from './PrefixFigure.vue'
import ReturnFigure from './ReturnFigure.vue'
import ControllerLab from './ControllerLab.vue'

// «La ruta y el controlador»: the class that answers requests, how a route is matched, a common
// beginning for many, and what a method's return turns into.
const controller = [
  'Una clase **controlador|violet** es la que atiende las peticiones. Se marca con `@RestController`.',
  'Y es un **bean** como los de la lección anterior: Spring crea **un** objeto de ella y lo guarda en el contenedor.',
  'Cada método con `@GetMapping` es una ruta que ese bean atiende. Spring las apunta todas en su mapa.',
  'Llega una petición: Spring mira su ruta en el mapa, **llama al método** de ese bean y envía en la respuesta lo que devuelve.',
]
const match = [
  'La ruta de la petición tiene que ser **exactamente** una de las del mapa.',
  '`/Oferta` no es `/oferta`: las mayúsculas cuentan. Respuesta: `404`.',
  'Tampoco es la misma `/oferta/`, con la barra del final. Otro `404`.',
  'Y la petición tiene un método, como `GET` o `POST`. `@GetMapping` solo atiende `GET`: con `POST` la ruta existe pero no para eso, y Spring responde `405`.',
  'Y para cada ruta y método, **un solo** método. Si dos la repiten, Spring no sabe a cuál llamar: avisa de que está repetida y la aplicación **no arranca**.',
]
const prefix = [
  'Si todas las rutas de una clase empiezan igual, lo escribes una vez por método.',
  '`@RequestMapping` en la clase pone **el principio** de todas sus rutas.',
  'La ruta completa es el principio **más** la del método. Aquí hay dos.',
  'Sin ese principio, `/oferta` ya no existe: la ruta del método es solo la mitad.',
]
const returns = [
  'Con `@RestController`, lo que devuelve el método **es** el contenido de la respuesta, con un `200`. Aquí, el texto `Hola`.',
  'Con `@Controller` es distinto: lo que devuelve es el nombre de una **vista|pink**, una página de la carpeta `templates/`.',
  '`return "inicio"` envía la página `templates/inicio.html`. (Las páginas se sirven con el starter de Thymeleaf, y rellenarlas con datos es el siguiente tema.)',
  'Si esa página no existe, no hay nada que enviar y Spring responde `500`: el código de «algo ha fallado dentro del servidor».',
]
const mid = [
  {
    ask: 'Un método con `@GetMapping("/oferta")`. Llega `GET /oferta/`, con una barra al final. ¿Qué responde?',
    options: [
      { text: '`404`', ok: true, why: 'La ruta tiene que ser exactamente la del mapa, y la barra del final la cambia.' },
      { text: '`200`: la barra no importa', ok: false, why: 'Sí importa: no es la misma ruta.' },
      { text: '`405`', ok: false, why: 'Un `405` es cuando la ruta existe pero no para ese método (`GET`, `POST`…).' },
    ],
  },
  {
    ask: 'El mismo método. Llega `POST /oferta`.',
    options: [
      { text: '`404`: esa ruta no existe', ok: false, why: 'La ruta sí existe, solo que para `GET`.' },
      { text: '`200`: la ruta es la misma', ok: false, why: '`@GetMapping` solo atiende `GET`.' },
      { text: '`405`', ok: true, why: 'La ruta existe, pero no para `POST`.' },
    ],
  },
]
const question = 'Una clase lleva `@RequestMapping("/tienda")` y un método `@GetMapping("/oferta")`. ¿Qué ruta atiende ese método?'
const options = [
  { text: '`/tienda/oferta`', ok: true, why: 'El principio de la clase más la ruta del método.' },
  { text: '`/oferta`', ok: false, why: 'Falta el principio que pone `@RequestMapping` en la clase.' },
  { text: '`/tienda`', ok: false, why: 'Esa es solo la mitad: falta la ruta del método.' },
  { text: 'Las dos, `/tienda` y `/oferta`', ok: false, why: 'Se suman en una sola ruta, no son dos.' },
]
const recap = [
  'Un **controlador|violet** es un bean con métodos marcados con `@GetMapping`: cada uno atiende una ruta.',
  'La ruta tiene que coincidir **exactamente**, y el método también: si no, `404` o `405`. El nombre del método no cuenta.',
  '`@RequestMapping` en la clase pone el **principio** de todas sus rutas.',
  'Con `@RestController`, lo que devuelve el método es la respuesta. Con `@Controller`, el nombre de una **vista|pink**.',
]
</script>

<template>
  <RBlock id="intro" title="La ruta y el controlador" layout="center">
    <div class="text-center">
      <span class="rt-tile rt-violet rt-ink mx-auto"><Link2 class="!size-24" aria-hidden="true" /></span>
      <h1>La ruta y el controlador</h1>
      <p>Quién atiende cada dirección, y qué se contesta.</p>
    </div>
  </RBlock>

  <RScene id="controller" title="El controlador" :says="controller" v-slot="{ step }">
    <ControllerFigure :step="step" />
  </RScene>

  <RScene id="match" title="La ruta tiene que coincidir" :says="match" v-slot="{ step }">
    <MatchFigure :step="step" />
  </RScene>

  <RBlock id="mid" title="¿Qué responde?" layout="ex" gate="q1" :total="2" heading="¿Qué responde?" kind="Mira la ruta y el método" :icon="Search" color="blue">
    <PredictExercise :rounds="mid" />
  </RBlock>

  <RScene id="prefix" title="Un principio común" :says="prefix" v-slot="{ step }">
    <PrefixFigure :step="step" />
  </RScene>

  <RScene id="return" title="Qué se contesta" :says="returns" v-slot="{ step }">
    <ReturnFigure :step="step" />
  </RScene>

  <RBlock id="lab" title="Pruébalo" layout="figure">
    <h2 class="text-center">Pruébalo</h2>
    <p class="text-center"><RText text="Cambia la marca de la clase y lo que devuelve. Existe una página `templates/inicio.html`." /></p>
    <ControllerLab class="mt-4" />
  </RBlock>

  <RBlock id="check" title="Comprueba la idea" layout="ex" gate="q2" :total="1" heading="Comprueba la idea" kind="Una sola respuesta es la buena" :icon="CircleHelp" color="blue">
    <QuizExercise :question="question" :options="options" />
  </RBlock>

  <RBlock id="recap" title="Lo que te llevas" layout="center">
    <span class="rt-tile"><BookOpen class="rt-violet rt-ink !size-11" aria-hidden="true" /></span>
    <h2>Lo que te llevas</h2>
    <ul class="grid gap-3">
      <li v-for="r in recap" :key="r" class="text-lg leading-relaxed text-fg-secondary"><RText :text="r" /></li>
    </ul>
    <RNext />
  </RBlock>
</template>
