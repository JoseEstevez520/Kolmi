<script setup>
import { Blocks, Code, Compass, FileText, Flag, Keyboard, Layout, Link2, Map, Route, Search, SquareDashedMousePointer, Stethoscope } from '@lucide/vue'
import RBlock from '../../../components/routes/RBlock.vue'
import RNext from '../../../components/routes/RNext.vue'
import RelateExercise from '../../../components/routes/RelateExercise.vue'
import SortExercise from '../../../components/routes/SortExercise.vue'
import PredictExercise from '../../../components/routes/PredictExercise.vue'
import BlocksExercise from '../../../components/routes/BlocksExercise.vue'
import GapsExercise from '../../../components/routes/GapsExercise.vue'
import LongExercise from '../../../components/routes/LongExercise.vue'
import { mcpUrl } from '../../../lib/mcp-clients.js'
import { longPrompt } from '../longPrompt.js'
import RouteMapExercise from '../shared/RouteMapExercise.vue'

const pairs = [
  { id: 'controller', term: 'Controlador', icon: Route, color: 'violet', desc: 'Un bean cuyos métodos atienden peticiones', why: 'Es una clase, y Spring crea un objeto de ella.' },
  { id: 'route', term: 'Ruta', icon: Link2, color: 'blue', desc: 'La parte de la dirección que dice qué se pide', why: 'Es una parte de la dirección, no una clase.' },
  { id: 'request', term: '`@RequestMapping`', icon: Map, color: 'green', desc: 'En una clase, pone el principio de todas sus rutas', why: 'Va en la clase, y no atiende ninguna ruta por sí sola.' },
  { id: 'view', term: 'Vista', icon: Layout, color: 'pink', desc: 'Una página de la carpeta `templates/`', why: 'Es una página, no un método ni una marca.' },
  { id: 'controllerMark', term: '`@Controller`', icon: FileText, color: 'amber', desc: 'Marca una clase cuyos métodos devuelven el nombre de una vista', why: 'Esta devuelve nombres de vistas; la otra, el contenido.' },
]

const who = [
  { text: 'Lo que devuelve el método **es** el contenido de la respuesta', answer: 'rest', why: 'El contenido sale directo del método.' },
  { text: 'Lo que devuelve el método es el nombre de una página de `templates/`', answer: 'controller', why: 'Devuelve un nombre, no un contenido.' },
  { text: '`return "Hola"` y el navegador muestra «Hola»', answer: 'rest', why: 'El texto va tal cual a la respuesta.' },
  { text: '`return "inicio"` y se ve `inicio.html`', answer: 'controller', why: 'Es el nombre de una vista.' },
  { text: 'Si no existe esa página, error `500`', answer: 'controller', why: 'Solo hay páginas que buscar con esta marca.' },
]
const marks = [
  { id: 'rest', label: '`@RestController`', icon: Code },
  { id: 'controller', label: '`@Controller`', icon: Layout },
]

const files = [
  { name: 'Tienda.java (com.ejemplo.tienda)', code: `@RestController\n@RequestMapping("/tienda")\npublic class Tienda {\n    @GetMapping("/oferta")\n    String oferta() { … }\n\n    @GetMapping({"/", "/inicio"})\n    String portada() { … }\n}` },
  { name: 'Paginas.java (com.ejemplo.tienda)', code: `@Controller\npublic class Paginas {\n    @GetMapping("/bienvenida")\n    String pagina() {\n        return "inicio";\n    }\n}` },
]
const candidates = [
  { url: 'GET /tienda/oferta', works: true, why: 'El principio de la clase más la ruta del método.' },
  { url: 'GET /oferta', works: false, why: 'Falta el principio: la ruta del método es solo la mitad.' },
  { url: 'GET /tienda/inicio', works: true, why: 'Un método con dos rutas las atiende las dos, las dos con el principio.' },
  { url: 'GET /tienda/Oferta', works: false, why: 'Las mayúsculas cuentan.' },
  { url: 'GET /bienvenida', works: true, why: 'Es la ruta de `Paginas`, que envía la página `inicio`.' },
  { url: 'GET /inicio', works: false, why: '`inicio` es el nombre de la vista, no una ruta de `Paginas`.' },
]

const page = (mark, value) => `${mark}\npublic class Paginas {\n\n    @GetMapping("/pagina")\n    String pagina() {\n        return ${value};\n    }\n}`
const sees = [
  {
    ask: 'Existe `templates/inicio.html`. Llega `GET /pagina`. ¿Qué recibe el navegador?',
    code: page('@RestController', '"inicio"'),
    options: [
      { text: 'El texto `inicio`', ok: true, why: 'Con `@RestController`, lo que devuelve el método es el contenido.' },
      { text: 'La página `inicio.html`', ok: false, why: 'Eso pasa con `@Controller`, no con esta marca.' },
      { text: 'Un `500`', ok: false, why: 'No hay nada que buscar: el texto se envía tal cual.' },
    ],
  },
  {
    ask: 'Con la misma página y la marca cambiada.',
    code: page('@Controller', '"inicio"'),
    options: [
      { text: 'El texto `inicio`', ok: false, why: 'Con `@Controller`, lo que devuelve es el nombre de una vista.' },
      { text: 'La página `inicio.html`', ok: true, why: '`inicio` es una vista, y existe.' },
      { text: 'Un `500`', ok: false, why: 'La vista existe, así que hay algo que enviar.' },
    ],
  },
  {
    ask: 'No existe ninguna página `otra`.',
    code: page('@Controller', '"otra"'),
    options: [
      { text: 'El texto `otra`', ok: false, why: 'Con `@Controller` es el nombre de una vista, no un texto.' },
      { text: 'Un `404`', ok: false, why: 'La ruta sí existe. Lo que falta es la página.' },
      { text: 'Un `500`', ok: true, why: 'La ruta se atiende, pero no hay página que enviar.' },
    ],
  },
  {
    ask: 'Un `@RestController` devuelve `"<h1>Hola</h1>"`. ¿Qué ves en el navegador?',
    options: [
      { text: 'Un título que dice «Hola»', ok: false, why: 'Para que el navegador dibuje las etiquetas tendría que ser una página HTML, y esto se envía como texto.' },
      { text: 'El texto `<h1>Hola</h1>`, con las etiquetas a la vista', ok: true, why: 'Se envía como texto, y el navegador lo enseña tal cual.' },
      { text: 'Un `500`', ok: false, why: 'Es un texto cualquiera: no hay nada que falle.' },
    ],
  },
]

const oferta = `@RestController
public class Tienda {

    @GetMapping("/oferta")
    String oferta() { return "Oferta"; }
}`
const codes = [
  {
    ask: 'Llega `GET /Oferta`. ¿Qué código responde?',
    code: oferta,
    grid: 'grid-cols-4',
    options: [
      { text: '200', ok: false, why: 'Las mayúsculas cuentan: no es la misma ruta.' },
      { text: '404', ok: true, why: 'Esa ruta no está en el mapa.' },
      { text: '405', ok: false, why: 'Un `405` es cuando la ruta existe, pero no para ese método.' },
      { text: '500', ok: false, why: 'No falla nada: simplemente no hay esa ruta.' },
    ],
  },
  {
    ask: 'Ahora `POST /oferta`.',
    code: oferta,
    grid: 'grid-cols-4',
    options: [
      { text: '200', ok: false, why: '`@GetMapping` solo atiende `GET`.' },
      { text: '404', ok: false, why: 'La ruta sí existe, solo que para `GET`.' },
      { text: '405', ok: true, why: 'La ruta existe, pero no para `POST`.' },
      { text: '500', ok: false, why: 'No falla nada: la petición no corresponde a ese método.' },
    ],
  },
  {
    ask: 'Ahora `GET /oferta/`.',
    code: oferta,
    grid: 'grid-cols-4',
    options: [
      { text: '200', ok: false, why: 'La barra del final cambia la ruta.' },
      { text: '404', ok: true, why: 'Tiene que ser exactamente `/oferta`.' },
      { text: '405', ok: false, why: 'El método es el correcto: lo que falla es la ruta.' },
      { text: '500', ok: false, why: 'Es solo una ruta que no está.' },
    ],
  },
]

const blocks = [
  {
    ask: 'La marca de la clase para que todas sus rutas empiecen por `/tienda`.',
    answer: ['@RequestMapping', '(', '"/tienda"', ')'],
    extra: ['@GetMapping', '@Controller'],
    traps: { '@GetMapping': 'Esa marca atiende una ruta de un método; no pone un principio.', '@Controller': 'Esa marca es para clases cuyos métodos devuelven vistas.' },
    why: 'El nombre de la marca y, entre paréntesis, el principio.',
  },
  {
    ask: 'Primera línea de una clase cuyos métodos devuelven vistas.',
    answer: ['@Controller', 'public', 'class', 'Paginas', '{'],
    extra: ['@RestController', 'interface'],
    traps: { '@RestController': 'Esa devuelve el contenido, no el nombre de una vista.', interface: 'Es una clase.' },
    why: 'La marca, y después la clase.',
  },
  {
    ask: 'Un método que envía la vista `inicio`.',
    answer: ['String', 'pagina', '(', ')', '{', 'return', '"inicio"', ';', '}'],
    extra: ['void', 'inicio'],
    traps: { void: 'Tiene que entregar el nombre de la vista.', inicio: 'El nombre de la vista es un texto, entre comillas.' },
    why: 'El método entrega un texto: el nombre de la vista.',
  },
]

const write = `[[rc]]
[[rm]]("/tienda")
public class Tienda {

    @GetMapping("/oferta")
    String oferta() {
        return "Oferta";
    }
}

[[c]]
public class Paginas {

    @GetMapping("/inicio")
    String pagina() {
        return "[[view]]";
    }
}`
const writeGaps = {
  rc: { accept: ['@RestController'], why: 'Los métodos de `Tienda` entregan un texto, el contenido de la respuesta.', width: 17 },
  rm: { accept: ['@RequestMapping'], why: 'La marca que pone el principio de las rutas de una clase.', width: 16 },
  c: { accept: ['@Controller'], why: '`Paginas` devuelve el nombre de una vista.', width: 12 },
  view: { accept: ['inicio'], why: 'El nombre de la página `templates/inicio.html`, sin más.', width: 8 },
}

const broken = [
  {
    ask: 'Dos métodos de la aplicación llevan `@GetMapping("/saludo")`. ¿Qué pasa?',
    options: [
      { text: 'No arranca: Spring no sabe cuál debe atender esa ruta', ok: true, why: 'Es lo que Spring llama un mapeo ambiguo, y lo avisa al arrancar.' },
      { text: 'Arranca, y atiende el que se escribió primero', ok: false, why: 'Spring no elige por ti.' },
      { text: 'Arranca, y la ruta da `404`', ok: false, why: 'Hay dos que la atienden: el problema es justo ese.' },
    ],
  },
  {
    ask: 'Quieres que `/` y `/home` den la misma portada. ¿Cuántos métodos hacen falta?',
    options: [
      { text: 'Uno, con `@GetMapping({"/", "/home"})`', ok: true, why: 'Un método puede atender varias rutas, entre llaves.' },
      { text: 'Dos, uno por ruta', ok: false, why: 'Valdrían, pero no hacen falta.' },
      { text: 'Uno, pero con dos `@GetMapping` iguales', ok: false, why: 'Se pone una marca con varios valores.' },
    ],
  },
  {
    ask: 'Cambias el nombre del método de `inicio()` a `portada()` y no tocas nada más. ¿Cambia su ruta?',
    options: [
      { text: 'No: la ruta la dice la marca, no el nombre', ok: true, why: 'El nombre del método no cuenta para las rutas.' },
      { text: 'Sí: ahora es `/portada`', ok: false, why: 'La ruta sigue siendo la de la marca.' },
      { text: 'Sí: deja de atender nada', ok: false, why: 'Atiende lo mismo que antes.' },
    ],
  },
]

const prompt = longPrompt({ topic: 'La ruta y el controlador', exercise: 'spring-boot/primera-ruta', mcpUrl: mcpUrl() })
const todos = [
  'Un bean `Saludador`, que `/saludo` usa pidiéndolo en el constructor.',
  'Un controlador `Tienda`, con el principio `/tienda` y la ruta `/oferta`.',
  'Un controlador `Paginas` que envía la vista `inicio`, y la página `inicio.html`.',
]
</script>

<template>
  <RBlock id="intro" title="Práctica" layout="center">
    <div class="text-center">
      <span class="rt-tile rt-violet rt-ink mx-auto"><Link2 class="!size-16" aria-hidden="true" /></span>
      <h1>Práctica</h1>
      <p>Ocho ejercicios, y uno largo en tu ordenador.</p>
    </div>
  </RBlock>

  <RBlock id="relate" title="Relaciona" layout="ex" gate="e1" :total="5" heading="Relaciona" kind="Cada palabra con lo que es" :icon="Link2" color="violet">
    <RelateExercise :pairs="pairs" />
  </RBlock>

  <RBlock id="who" title="¿Qué marca es?" layout="ex" gate="e2" :total="5" heading="¿Qué marca es?" kind="`@RestController` o `@Controller`" :icon="Search" color="blue">
    <SortExercise :items="who" :choices="marks" />
  </RBlock>

  <RBlock id="map" title="El mapa de rutas" layout="ex" gate="e3" :total="6" heading="El mapa de rutas" kind="Qué contesta Spring a cada petición" :icon="Map" color="cyan">
    <RouteMapExercise note="La clase principal está en `com.ejemplo.tienda`, y existe `templates/inicio.html`." :files="files" :candidates="candidates" />
  </RBlock>

  <RBlock id="sees" title="¿Qué recibe el navegador?" layout="ex" gate="e4" :total="4" heading="¿Qué recibe el navegador?" kind="Mira la marca y lo que devuelve" :icon="Layout" color="pink">
    <PredictExercise :rounds="sees" />
  </RBlock>

  <RBlock id="codes" title="¿Qué código responde?" layout="ex" gate="e5" :total="3" heading="¿Qué código responde?" kind="200, 404, 405 o 500" :icon="Compass" color="amber">
    <PredictExercise :rounds="codes" />
  </RBlock>

  <RBlock id="blocks" title="Móntalo con piezas" layout="ex" gate="e6" :total="3" heading="Móntalo con piezas" kind="Sobran algunas" :icon="Blocks" color="green">
    <BlocksExercise :rounds="blocks" />
  </RBlock>

  <RBlock id="write" title="Escribe dos controladores" layout="ex" gate="e7" :total="4" heading="Escribe dos controladores" kind="Uno entrega texto, y otro una vista" :icon="Keyboard" color="violet">
    <GapsExercise :code="write" :gaps="writeGaps" />
  </RBlock>

  <RBlock id="broken" title="Algo no va" layout="ex" gate="e8" :total="3" heading="Algo no va" kind="Encuentra qué pasa" :icon="Stethoscope" color="green">
    <PredictExercise :rounds="broken" />
  </RBlock>

  <RBlock id="long" title="En tu ordenador" layout="ex" heading="En tu ordenador" kind="Tus primeras rutas de verdad, con tu agente. Opcional" :icon="SquareDashedMousePointer" color="violet">
    <LongExercise statement="La tienda de antes, con un controlador por montar. Tu agente la monta y tú haces tres cosas." :todos="todos" :prompt="prompt" />
  </RBlock>

  <RBlock id="done" title="Práctica completada" layout="center">
    <div class="text-center">
      <span class="rt-tile rt-green rt-ink mx-auto"><Flag aria-hidden="true" /></span>
      <h2>Práctica completada</h2>
      <p>Ya sabes qué atiende cada ruta y qué se contesta.</p>
    </div>
    <RNext />
  </RBlock>
</template>
