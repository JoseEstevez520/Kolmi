<script setup>
import { Blocks, Code, Compass, FileText, Flag, Keyboard, Layout, Link2, Map, Route, Search, SquareDashedMousePointer, Stethoscope } from '@lucide/vue'
import RBlock from '../../../components/routes/RBlock.vue'
import RNext from '../../../components/routes/RNext.vue'
import RelateExercise from '../../../components/routes/RelateExercise.vue'
import SortExercise from '../../../components/routes/SortExercise.vue'
import PredictExercise from '../../../components/routes/PredictExercise.vue'
import GapsExercise from '../../../components/routes/GapsExercise.vue'
import LongExercise from '../../../components/routes/LongExercise.vue'
import { mcpUrl } from '../../../lib/mcp-clients.js'
import { longPrompt } from '../longPrompt.js'
import RouteMapExercise from '../shared/RouteMapExercise.vue'
import StatusLabExercise from '../shared/StatusLabExercise.vue'
import TraceExercise from '../shared/TraceExercise.vue'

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

const traceCode = `@Service
public class Turnos {
    private int numero = 0;

    public int siguiente() {
        numero = numero + 1;
        return numero;
    }
}

@RestController
public class Cola {
    private final Turnos turnos;

    public Cola(Turnos turnos) {
        this.turnos = turnos;
    }

    @GetMapping("/turno")
    int turno() { return turnos.siguiente(); }

    @GetMapping("/hora")
    String hora() { return "10:15"; }
}`
const traceSteps = [
  {
    request: 'GET /turno', lines: '5-7,19-20', after: { numero: 1 }, response: '1', options: ['0', '1', '2'],
    why: 'Spring creó un solo `Turnos` al arrancar, con `numero` en 0. La llamada lo sube a 1 y lo devuelve.',
    wrong: { 0: 'Eso es lo que vale antes de la petición; el método lo sube antes de devolverlo.', 2: 'Es la primera petición: `numero` empezaba en 0.' },
  },
  {
    request: 'GET /turno', lines: '5-7,19-20', after: { numero: 2 }, response: '2', options: ['1', '2', '3'],
    why: 'Es el mismo `Turnos` de antes y se acuerda de su atributo: 1 más 1.',
    wrong: { 1: 'Así sería si cada petición tuviera su propio `Turnos` nuevo, pero Spring crea un solo objeto por bean.', 3: 'Aún no se ha llamado tres veces: van dos.' },
  },
  {
    request: 'GET /hora', lines: '22-23', after: {}, response: '10:15', options: ['2', '3', '10:15'],
    why: 'Esta ruta no llama a `Turnos`, así que `numero` sigue valiendo 2.',
    wrong: { 2: 'Ese es el valor de `numero`, pero esta ruta no lo usa: devuelve un texto fijo.', 3: 'Esta ruta no toca `Turnos`: `numero` no cambia.' },
  },
  {
    request: 'GET /turno', lines: '5-7,19-20', after: { numero: 3 }, response: '3', options: ['1', '3', '4'],
    why: '`numero` seguía en 2 y la petición `/hora` no lo cambió: ahora sube a 3.',
    wrong: { 1: 'Nada ha empezado de cero: el objeto sigue siendo el mismo.', 4: 'Solo han llamado a `/turno` tres veces, y `/hora` no cuenta.' },
  },
]

const lab = `@RestController
public class Tienda {

    @GetMapping("/oferta")
    String oferta() { return "Oferta"; }

    @GetMapping("/contacto")
    String contacto() { return "Contacto"; }
}`
const labRoutes = [
  { method: 'GET', path: '/oferta', line: 4 },
  { method: 'GET', path: '/contacto', line: 7 },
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

  <RBlock id="codes" title="Consigue los tres códigos" layout="ex" gate="e5" :total="3" heading="Consigue los tres códigos" kind="Prueba peticiones hasta que conteste 200, 404 y 405" :icon="Compass" color="amber">
    <StatusLabExercise :code="lab" :routes="labRoutes" :tries="['/oferta', '/contacto', '/Oferta', '/oferta/']" />
  </RBlock>

  <RBlock id="trace" title="Sigue las peticiones" layout="ex" gate="e6" :total="4" heading="Sigue las peticiones" kind="Mira qué recuerda el programa entre una petición y otra" :icon="Blocks" color="green">
    <TraceExercise :code="traceCode" :memory="{ numero: 0 }" title="Lo que recuerda el único Turnos" :steps="traceSteps" />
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
