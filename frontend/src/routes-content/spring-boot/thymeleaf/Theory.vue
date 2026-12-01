<script setup>
import { BookOpen, CircleHelp, Search } from '@lucide/vue'
import RBlock from '../../../components/routes/RBlock.vue'
import RNext from '../../../components/routes/RNext.vue'
import RScene from '../../../components/routes/RScene.vue'
import RText from '../../../components/routes/RText.vue'
import QuizExercise from '../../../components/routes/QuizExercise.vue'
import PredictExercise from '../../../components/routes/PredictExercise.vue'
import { ThymeleafLogo } from '../../../components/routes/logos.js'
import PageFigure from './PageFigure.vue'
import ModelFigure from './ModelFigure.vue'
import TrioFigure from './TrioFigure.vue'
import TemplateLab from './TemplateLab.vue'
import LinkFigure from './LinkFigure.vue'
import FragmentFigure from './FragmentFigure.vue'
import { AVISO, LISTA, OFERTA, OFERTA_MODEL, SIN_AVISO, TITULO } from './templates.js'

// «Thymeleaf y el Model»: a page with holes, the table of data that fills them, and the few marks
// that say what to do with each datum.
const page = [
  'Hasta ahora, una **vista|pink** era una página escrita de antemano: `templates/inicio.html` enseña siempre lo mismo.',
  'Pero la oferta de una tienda cambia: hoy un teclado, mañana un ratón. No vas a escribir una página para cada producto.',
  'Una **plantilla|pink** es una vista con huecos. En este `<h1>` no está escrito «Teclado»: está el sitio donde irá el dato.',
  '`th:text` es una marca que lee Thymeleaf, como Spring lee las anotaciones: dice «pon aquí un dato». Y `${producto}`, cuál: el que se llama `producto`.',
  '**Thymeleaf|green** es el motor de plantillas: el programa que rellena los huecos. Sustituye lo de dentro de la etiqueta por el dato y envía al navegador una página normal. Lo trae el starter de Thymeleaf.',
]
const model = [
  '¿De dónde sale «Teclado»? Del controlador. Entre él y la plantilla va el **Model|cyan**: una tabla de datos, cada uno con su nombre.',
  'Para usarlo, el método lo pide como parámetro: `Model model`. Spring, al llamar al método, le pasa uno vacío.',
  '`addAttribute` mete un dato en el Model: primero su nombre y después su valor.',
  'Cada llamada añade una fila. Aquí, el precio.',
]
const arrive = [
  'El método devuelve el nombre de la vista, `oferta`, igual que en la lección anterior.',
  'Spring le da a Thymeleaf dos cosas: la plantilla `oferta.html` y el Model. Cada `${…}` busca su nombre en la tabla, y la página se envía.',
  'El Model no recuerda nada: cada petición llama al método otra vez y empieza con uno vacío. (El bean es uno solo, y sí recuerda.)',
]
const missing = [
  'Lo que hay dentro de la etiqueta, `Producto`, es solo un ejemplo. Si abres `oferta.html` tú solo, sin Spring, eso es lo que se ve.',
  'Con Spring, Thymeleaf lo sustituye por el dato del Model.',
  '¿Y si el Model no trae ese dato? No hay error: la etiqueta se queda **vacía**, y el ejemplo tampoco aparece.',
  'Pasa lo mismo si te equivocas de nombre. Las mayúsculas cuentan: `Producto` no es `producto`. Y nadie te avisa.',
]
const show = [
  '`th:if` deja la etiqueta (aquí un `<p>`, un párrafo) solo si su dato es verdadero, `true`.',
  'Si es falso, o no está en el Model, la etiqueta no sale: no se queda vacía, desaparece.',
  '`th:unless` es lo contrario: deja la etiqueta solo si el dato **no** es verdadero.',
]
const each = [
  'A veces el dato es una **lista|amber**: varios valores juntos, en orden. Se mete con `List.of(…)`.',
  '`th:each` repite la etiqueta una vez por cada elemento. `parecido : ${parecidos}` se lee: «cada `parecido` de la lista `parecidos`».',
  '`parecido` es un nombre que eliges: dentro de la etiqueta vale el elemento de turno. (`<ul>` es una lista en HTML y `<li>`, cada punto de ella.) Dos elementos, dos `<li>`.',
  'Con tres elementos, tres `<li>`. Con una lista vacía, ninguno, y sin error.',
]
const link = [
  'Un enlace es la etiqueta `<a>`. Para que apunte a una ruta de tu controlador se usa `th:href` con `@{…}`: la ruta va entre las llaves.',
  'El navegador recibe un enlace normal, sin marcas `th:`.',
  'Y si la aplicación se publica bajo un principio común, como `/tienda`, `@{…}` lo añade solo.',
]
const fragment = [
  'Casi todas las páginas llevan la misma cabecera. Copiarla en cada plantilla te obliga a cambiarla en todas.',
  'Se guarda una vez, en un **fragmento|amber**: un trozo de plantilla con nombre. `th:fragment` lo nombra: aquí, `cabecera`.',
  'Cada plantilla lo pide con `th:replace`: Thymeleaf cambia esa etiqueta por el fragmento. Se cambia en un sitio y cambia en todas.',
]

// What each step of the scenes that share the template, the Model and the page puts on screen.
const missingFig = [
  { nodes: [TITULO], model: {}, showModel: false, highlight: '1', els: [{ tag: 'h1', text: 'Producto' }], url: 'oferta.html, abierto sin Spring' },
  { nodes: [TITULO], model: { producto: 'Teclado' }, highlight: '1', lit: ['producto'], pageLit: true },
  { nodes: [TITULO], model: { precio: 49 }, highlight: '1', pageLit: true },
  { nodes: [TITULO], model: { Producto: 'Teclado' }, highlight: '1', lit: ['Producto'], pageLit: true },
]
const showFig = [
  { nodes: [TITULO, AVISO], model: { producto: 'Teclado', enOferta: true }, highlight: '2', lit: ['enOferta'] },
  { nodes: [TITULO, AVISO], model: { producto: 'Teclado', enOferta: false }, highlight: '2', lit: ['enOferta'] },
  { nodes: [TITULO, SIN_AVISO], model: { producto: 'Teclado', enOferta: false }, highlight: '2', lit: ['enOferta'] },
]
const two = ['Ratón', 'Pantalla']
const eachFig = [
  { nodes: [TITULO, LISTA], model: { producto: 'Teclado', parecidos: two }, lit: ['parecidos'], showPage: false },
  { nodes: [TITULO, LISTA], model: { producto: 'Teclado', parecidos: two }, highlight: '3', lit: ['parecidos'], showPage: false },
  { nodes: [TITULO, LISTA], model: { producto: 'Teclado', parecidos: two }, highlight: '3', lit: ['parecidos'] },
  { nodes: [TITULO, LISTA], model: { producto: 'Teclado', parecidos: [...two, 'Auriculares'] }, highlight: '3', lit: ['parecidos'] },
]

// Right after the Model: where each datum comes from.
const mid = [
  {
    ask: 'La plantilla tiene `<h1 th:text="${producto}">Producto</h1>`. ¿Qué enseña ese `<h1>`?',
    code: `@GetMapping("/oferta")
String oferta(Model model) {
    model.addAttribute("producto", "Ratón");
    return "oferta";
}`,
    options: [
      { text: 'Ratón', ok: true, why: 'Thymeleaf cambia lo de dentro de la etiqueta por el dato `producto` del Model.' },
      { text: 'Producto', ok: false, why: 'Eso es solo el ejemplo que hay dentro de la etiqueta: Thymeleaf lo sustituye por el dato.' },
      { text: 'producto', ok: false, why: 'Es el nombre del dato, no su valor: lo que se enseña es el valor.' },
    ],
  },
  {
    ask: '¿Quién crea el Model que recibe el método?',
    options: [
      { text: 'Spring: lo pasa vacío al llamar al método', ok: true, why: 'El método solo lo pide como parámetro, y Spring se lo da.' },
      { text: 'El método, con `new Model()`', ok: false, why: 'El método no lo crea: lo pide, y Spring se lo pasa al llamarlo.' },
      { text: 'Thymeleaf, al leer la plantilla', ok: false, why: 'Thymeleaf solo lee el Model, cuando el método ya lo ha rellenado.' },
    ],
  },
]

const question = 'La plantilla tiene `<li th:each="p : ${productos}" th:text="${p}">Producto</li>` y el Model trae `productos` con tres elementos. ¿Cuántos `<li>` salen en la página?'
const options = [
  { text: 'Tres', ok: true, why: '`th:each` repite la etiqueta una vez por cada elemento de la lista.' },
  { text: 'Uno, con el texto «Producto»', ok: false, why: '«Producto» es solo el ejemplo de dentro: se sustituye, y la etiqueta se repite.' },
  { text: 'Uno solo, con los tres elementos juntos', ok: false, why: 'No los junta: repite la etiqueta, una vez por elemento.' },
  { text: 'Ninguno: falta un `th:if`', ok: false, why: '`th:if` solo decide si una etiqueta sale. `th:each` ya la pone una vez por elemento.' },
]
const recap = [
  'Una **plantilla|pink** es una vista con huecos. **Thymeleaf|green** los rellena con los datos del **Model|cyan**.',
  'El controlador mete cada dato con `addAttribute`, con su nombre, y devuelve el nombre de la plantilla. El Model es nuevo en cada petición.',
  '`th:text` pone un dato, `th:if` y `th:unless` deciden si la etiqueta sale, `th:each` la repite por cada elemento, `th:href` escribe un enlace y `th:replace` pone un fragmento.',
  'Si falta el dato, o te equivocas de nombre, no hay error: la etiqueta queda vacía.',
]
</script>

<template>
  <RBlock id="intro" title="Thymeleaf y el Model" layout="center">
    <div class="text-center">
      <span class="rt-tile mx-auto"><ThymeleafLogo class="!size-24" /></span>
      <h1>Thymeleaf y el Model</h1>
      <p>Cómo una página enseña datos que cambian.</p>
    </div>
  </RBlock>

  <RScene id="page" title="Una página con huecos" :says="page" v-slot="{ step }">
    <PageFigure :step="step" />
  </RScene>

  <RScene id="model" title="El Model" :says="model" v-slot="{ step }">
    <ModelFigure :step="step" />
  </RScene>

  <RScene id="arrive" title="Hasta la página" :says="arrive" v-slot="{ step }">
    <ModelFigure :step="step + 4" />
  </RScene>

  <RBlock id="mid" title="¿De dónde sale cada dato?" layout="ex" gate="q1" :total="2" heading="¿De dónde sale cada dato?" kind="Mira el Model y la plantilla" :icon="Search" color="blue">
    <PredictExercise :rounds="mid" />
  </RBlock>

  <RScene id="missing" title="Si falta el dato" :says="missing" v-slot="{ step }">
    <TrioFigure v-bind="missingFig[step]" />
  </RScene>

  <RScene id="show" title="Mostrar o esconder" :says="show" v-slot="{ step }">
    <TrioFigure v-bind="showFig[step]" />
  </RScene>

  <RScene id="each" title="Repetir" :says="each" v-slot="{ step }">
    <TrioFigure v-bind="eachFig[step]" />
  </RScene>

  <RBlock id="lab" title="Pruébalo" layout="figure">
    <h2 class="text-center">Pruébalo</h2>
    <p class="text-center"><RText text="Cambia los datos del Model y mira cómo se rellena la plantilla." /></p>
    <TemplateLab class="mt-4" :nodes="OFERTA" :model="OFERTA_MODEL" />
  </RBlock>

  <RScene id="link" title="Un enlace" :says="link" v-slot="{ step }">
    <LinkFigure :step="step" />
  </RScene>

  <RScene id="fragment" title="Un trozo que se repite" :says="fragment" v-slot="{ step }">
    <FragmentFigure :step="step" />
  </RScene>

  <RBlock id="check" title="Comprueba la idea" layout="ex" gate="q2" :total="1" heading="Comprueba la idea" kind="Una sola respuesta es la buena" :icon="CircleHelp" color="blue">
    <QuizExercise :question="question" :options="options" />
  </RBlock>

  <RBlock id="recap" title="Lo que te llevas" layout="center">
    <span class="rt-tile"><BookOpen class="rt-cyan rt-ink !size-11" aria-hidden="true" /></span>
    <h2>Lo que te llevas</h2>
    <ul class="grid gap-3">
      <li v-for="r in recap" :key="r" class="text-lg leading-relaxed text-fg-secondary"><RText :text="r" /></li>
    </ul>
    <RNext />
  </RBlock>
</template>
