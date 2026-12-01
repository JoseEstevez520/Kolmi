<script setup>
import { AtSign, BookOpen, CircleHelp, Search } from '@lucide/vue'
import RBlock from '../../../components/routes/RBlock.vue'
import RNext from '../../../components/routes/RNext.vue'
import RScene from '../../../components/routes/RScene.vue'
import RText from '../../../components/routes/RText.vue'
import RCode from '../../../components/routes/RCode.vue'
import QuizExercise from '../../../components/routes/QuizExercise.vue'
import PredictExercise from '../../../components/routes/PredictExercise.vue'
import { SpringLogo } from '../../../components/routes/logos.js'
import MarksFigure from './MarksFigure.vue'
import TargetsFigure from './TargetsFigure.vue'
import FormsFigure from './FormsFigure.vue'
import CompilerFigure from './CompilerFigure.vue'
import SpringReadsFigure from './SpringReadsFigure.vue'
import ThreeInOneFigure from './ThreeInOneFigure.vue'

// «Anotaciones»: what the marks with @ are, where they go, the shapes they take, who reads them
// and what Spring does with them.
const marks = [
  'En el código de Spring Boot has visto líneas que empiezan por `@`. Se llaman **anotaciones**.',
  'Una **anotación|amber** es una marca que va delante de una clase o de un método. **No cambia lo que el código hace**: da información sobre él.',
  'Por sí sola no hace nada. Sirve para que alguien la **lea**, y si nadie la lee, es como si no estuviera.',
  'Quien la lee decide qué hacer. Aquí hay dos lectores: el **compilador|violet** y **Spring|green**.',
]
const targets = [
  'Una marca va **justo encima** de lo que marca. Esta, de la clase entera.',
  'Esta, de un método: solo de ese.',
  'Cada marca se aplica a lo que tiene debajo, y una clase y sus métodos pueden llevar cada uno las suyas.',
  'Y una misma cosa puede llevar varias, una por línea. Ya las has visto juntas.',
]
const forms = [
  'Algunas son solo el nombre. `@RestController` no necesita nada más.',
  'Otras llevan **datos** entre paréntesis. A `@GetMapping` le dices la ruta.',
  'El dato puede llevar su **clave**, con `clave = valor`. Aquí, `path` o `value` dan igual: es lo mismo que sin clave.',
  'Si hay varios valores, van entre llaves y separados por comas. Este método atiende `/` y `/home`.',
]
const compiler = [
  '`@Override` la lee el compilador: dice que este método **cumple** el de la interfaz.',
  'Si no coincide (aquí, `envia` en vez de `enviar`), **no compila**: el compilador te avisa del fallo antes de ejecutar nada.',
  'Y si escribes mal la propia marca, `@Overide`, tampoco: no sabe qué es.',
]
const spring = [
  'Las demás las lee **Spring|green**, cuando arranca la aplicación.',
  'Recorre las clases del paquete de la clase principal y de los que cuelgan de él (lo viste con Maven), y mira sus marcas.',
  'Con cada marca hace lo que pide. `@GetMapping` dice: apunta esta ruta y este método. Es el **mapa de rutas|violet**.',
  'Lo que no lleva marca no existe para Spring. Un método sin `@GetMapping` no atiende nada, y **no da error**: su ruta da `404`. Una clase sin marca ni se mira, aunque sus métodos la lleven.',
]
const three = [
  '`@SpringBootApplication` parece una marca, pero **junta tres**.',
  'La primera es la **autoconfiguración|green**, la de la lección de Spring Boot.',
  'La segunda recorre el paquete buscando marcas, que es lo que acabas de ver. Por eso la clase principal va arriba.',
  'La tercera deja que esta clase añada piezas a Spring. Más adelante verás para qué.',
]
const midCode = `@RestController
public class Tienda {

    @GetMapping("/oferta")
    String oferta() { return "Oferta"; }

    @GetMapping(path = "/saludo")
    String hola() { return "Hola"; }

    String olvidado() { return "…"; }
}`
const mid = [
  {
    ask: 'Spring arranca con esta clase en el paquete de la principal. Llega `GET /saludo`. ¿Qué responde?',
    code: midCode,
    options: [
      { text: '`Hola`, con un `200`', ok: true, why: '`path = "/saludo"` es la ruta. El nombre del método, `hola`, no cuenta.' },
      { text: 'Un `404`, porque no se llama `saludo`', ok: false, why: 'Lo que cuenta es la marca. El nombre del método no tiene nada que ver con la ruta.' },
      { text: 'Un error al arrancar: falta el dato entre paréntesis', ok: false, why: 'Con `path = "/saludo"` el dato está, solo que lleva su clave.' },
    ],
  },
  {
    ask: 'Con la misma clase, llega `GET /olvidado`.',
    code: midCode,
    options: [
      { text: 'Un `404`, y no hubo ningún aviso', ok: true, why: 'El método no lleva marca, así que Spring no lo apunta. Y eso no es un error.' },
      { text: '`…`, porque el método existe', ok: false, why: 'Que exista no basta: Spring solo apunta lo que lleva su marca.' },
      { text: 'La aplicación no habría arrancado', ok: false, why: 'Una marca que falta no se avisa: simplemente no se apunta nada.' },
    ],
  },
]
const question = 'Una clase con `@RestController` tiene un método que devuelve `"Hola"` y se te olvida su `@GetMapping`. ¿Qué pasa?'
const options = [
  { text: 'Arranca sin ningún error, y esa ruta da `404`', ok: true, why: 'Spring solo apunta los métodos con su marca. Sin ella no hay nada que avisar.' },
  { text: 'No arranca: Spring avisa de que a un método le falta la marca', ok: false, why: 'Spring no sabe qué quisiste hacer con un método sin marca, y no lo trata como un fallo.' },
  { text: 'Atiende la ruta que tiene el mismo nombre que el método', ok: false, why: 'El nombre del método no sirve para nada en las rutas.' },
  { text: 'Atiende todas las rutas, porque la clase lleva `@RestController`', ok: false, why: '`@RestController` marca la clase. Cada ruta necesita la suya en su método.' },
]
const recap = [
  'Una **anotación|amber** es una marca con `@` que **no cambia** lo que hace el código: la lee alguien.',
  'Va justo encima de lo que marca, y puede llevar datos, con o sin su clave.',
  'La lee el **compilador|violet** (`@Override`) o **Spring|green**, que al arrancar recorre el paquete y apunta lo que cada marca pide.',
  '`@SpringBootApplication` son tres marcas en una. Sin marca, Spring no se entera, y no avisa.',
]
</script>

<template>
  <RBlock id="intro" title="Anotaciones" layout="center">
    <div class="text-center">
      <span class="rt-tile rt-amber rt-ink mx-auto"><AtSign class="!size-24" aria-hidden="true" /></span>
      <h1>Anotaciones</h1>
      <p>Las marcas con <code class="rt-code">@</code>: qué son y quién las lee.</p>
    </div>
  </RBlock>

  <RScene id="marks" title="Una marca en el código" :says="marks" v-slot="{ step }">
    <MarksFigure :step="step" />
  </RScene>

  <RScene id="targets" title="Dónde se pone" :says="targets" v-slot="{ step }">
    <TargetsFigure :step="step" />
  </RScene>

  <RScene id="forms" title="Con datos y sin ellos" :says="forms" v-slot="{ step }">
    <FormsFigure :step="step" />
  </RScene>

  <RScene id="compiler" title="La lee el compilador" :says="compiler" v-slot="{ step }">
    <CompilerFigure :step="step" />
  </RScene>

  <RScene id="spring" title="La lee Spring" :says="spring" v-slot="{ step }">
    <SpringReadsFigure :step="step" />
  </RScene>

  <RBlock id="mid" title="Haz de Spring" layout="ex" gate="q1" :total="2" heading="Haz de Spring" kind="Lee las marcas" :icon="Search" color="green">
    <PredictExercise :rounds="mid" />
  </RBlock>

  <RScene id="three" title="Tres marcas en una" :says="three" v-slot="{ step }">
    <ThreeInOneFigure :step="step" />
  </RScene>

  <RBlock id="bridge" title="Una marca más" layout="center">
    <div class="text-center">
      <SpringLogo class="mx-auto mb-5 !size-16" />
      <h2>Una marca más</h2>
      <p>Hay una que dice: «<strong>crea tú un objeto de esta clase</strong>».</p>
      <RCode :code="'@Component\npublic class Correo implements Mensajero { … }'" highlight="1" class="mx-auto mt-3 max-w-md" />
      <p class="mt-4">Es el siguiente tema.</p>
    </div>
  </RBlock>

  <RBlock id="check" title="Comprueba la idea" layout="ex" gate="q2" :total="1" heading="Comprueba la idea" kind="Una sola respuesta es la buena" :icon="CircleHelp" color="blue">
    <QuizExercise :question="question" :options="options" />
  </RBlock>

  <RBlock id="recap" title="Lo que te llevas" layout="center">
    <span class="rt-tile"><BookOpen class="rt-amber rt-ink !size-11" aria-hidden="true" /></span>
    <h2>Lo que te llevas</h2>
    <ul class="grid gap-3">
      <li v-for="r in recap" :key="r" class="text-lg leading-relaxed text-fg-secondary"><RText :text="r" /></li>
    </ul>
    <RNext />
  </RBlock>
</template>
