<script setup>
import { AtSign, Blocks, FileCheck, Flag, Keyboard, Languages, Link2, Map, Search, Stethoscope } from '@lucide/vue'
import RBlock from '../../../components/routes/RBlock.vue'
import RNext from '../../../components/routes/RNext.vue'
import RelateExercise from '../../../components/routes/RelateExercise.vue'
import SortExercise from '../../../components/routes/SortExercise.vue'
import PredictExercise from '../../../components/routes/PredictExercise.vue'
import GapsExercise from '../../../components/routes/GapsExercise.vue'
import BlocksExercise from '../../../components/routes/BlocksExercise.vue'
import { SpringLogo } from '../../../components/routes/logos.js'
import RouteMapExercise from '../shared/RouteMapExercise.vue'

const pairs = [
  { id: 'anno', term: 'Anotación', icon: AtSign, color: 'amber', desc: 'Una marca con `@` que no cambia lo que hace el código', why: 'Una anotación no hace nada por sí sola: alguien la lee.' },
  { id: 'override', term: '`@Override`', icon: Languages, color: 'violet', desc: 'La lee el compilador: este método cumple el de la interfaz', why: 'A esta no la lee Spring.' },
  { id: 'get', term: '`@GetMapping`', icon: Map, color: 'green', desc: 'La lee Spring: apunta una ruta y el método que la atiende', why: 'Esta es de Spring, y trabaja al arrancar.' },
  { id: 'rest', term: '`@RestController`', icon: SpringLogo, color: 'green', desc: 'Marca una clase cuyos métodos entregan el contenido de la respuesta', why: 'Esta marca una clase entera, no un método.' },
  { id: 'boot', term: '`@SpringBootApplication`', icon: AtSign, color: 'pink', desc: 'Son tres marcas en una, y va en la clase principal', why: 'Esta es la que lleva la clase con `main`.' },
]

const who = [
  { text: 'Si no coincide con el método de la interfaz, avisa al compilar', answer: 'compiler', why: 'Avisar al compilar es cosa del compilador.' },
  { text: 'Apunta qué método atiende `/saludo`', answer: 'spring', why: 'El mapa de rutas lo lleva Spring.' },
  { text: 'Se mira al arrancar la aplicación, recorriendo el paquete', answer: 'spring', why: 'Es Spring quien recorre el paquete.' },
  { text: 'Si falta, la ruta da `404` y nadie avisa de nada', answer: 'spring', why: 'El compilador no sabe de rutas.' },
  { text: 'La marca que sale mal escrita en `@Overide`', answer: 'compiler', why: 'Es la marca que lee el compilador.' },
]
const readers = [
  { id: 'compiler', label: 'El compilador', icon: Languages },
  { id: 'spring', label: 'Spring', icon: SpringLogo },
]

const notas = `@RestController
public class Notas {

    @GetMapping("/notas")
    String lista() { return "Lista"; }

    @GetMapping(value = "/media")
    String media() { return "7,5"; }

    String borrar() { return "Borrado"; }
}`
const reading = [
  {
    ask: 'Esta clase está en el paquete de la clase principal. Llega `GET /media`. ¿Qué responde?',
    code: notas,
    options: [
      { text: '`7,5`, con un `200`', ok: true, why: '`value = "/media"` es la ruta de ese método.' },
      { text: 'Un `404`, porque lleva `value` en vez de la ruta sola', ok: false, why: 'Con o sin clave, el dato es el mismo.' },
      { text: 'Un error al arrancar', ok: false, why: 'Las dos formas están bien escritas.' },
    ],
  },
  {
    ask: 'Con la misma clase, llega `GET /borrar`.',
    code: notas,
    options: [
      { text: '`Borrado`, porque el método existe', ok: false, why: 'Spring solo apunta lo que lleva su marca.' },
      { text: 'Un `404`, y ningún aviso de que falta una marca', ok: true, why: '`borrar()` no lleva `@GetMapping`, así que no atiende ninguna ruta.' },
      { text: 'La aplicación no arranca', ok: false, why: 'Que falte una marca no es un fallo para Spring.' },
    ],
  },
  {
    ask: 'Y ahora llega `GET /lista`.',
    code: notas,
    options: [
      { text: '`Lista`, porque el método se llama así', ok: false, why: 'El nombre del método no cuenta para las rutas.' },
      { text: 'Un `404`: la ruta de ese método es `/notas`', ok: true, why: 'La ruta la dice la marca, no el nombre del método.' },
      { text: 'La aplicación no arranca', ok: false, why: 'Nada de esto es un error de arranque.' },
    ],
  },
]

const setup = `public interface Mensajero {
    void enviar(String texto);
}

public class Sms implements Mensajero {
    …
}`
const judge = (ask, line, ok, why) => ({
  ask,
  code: `${setup.replace('    …', `    ${line}`)}`,
  grid: 'grid-cols-2',
  options: [
    { text: 'Compila', ok, why: ok ? why : 'Compara el método con el de la interfaz.' },
    { text: 'No compila', ok: !ok, why: ok ? 'Todo coincide, así que el compilador no tiene queja.' : why },
  ],
})
const compiles = [
  judge('¿Compila `Sms` con este método?', '@Override\n    public void enviar(String texto) { }', true, 'Cumple el método de la interfaz, y la marca lo confirma.'),
  judge('¿Y con este?', '@Override\n    public void envia(String texto) { }', false, '`@Override` dice que cumple un método de la interfaz, y `envia` no está en ella.'),
  judge('¿Y con este?', '@override\n    public void enviar(String texto) { }', false, 'Java distingue mayúsculas: `@override` no es una marca que exista.'),
  judge('¿Y con este?', '@Override\n    void enviar(String texto) { }', false, 'Un método que cumple el de una interfaz se escribe con `public`.'),
]

const blocks = [
  {
    ask: 'Marca un método para que atienda `/oferta`.',
    answer: ['@GetMapping', '(', '"/oferta"', ')'],
    extra: ['@Override', '"/oferta/"'],
    traps: { '@Override': 'Esa marca la lee el compilador, no apunta rutas.', '"/oferta/"': 'Esa ruta acaba en barra, y no es `/oferta`.' },
    why: 'El nombre de la marca y, entre paréntesis y entre comillas, la ruta.',
  },
  {
    ask: 'La misma ruta, ahora con su clave.',
    answer: ['@GetMapping', '(', 'path', '=', '"/oferta"', ')'],
    alt: [['@GetMapping', '(', 'value', '=', '"/oferta"', ')']],
    extra: ['value', ':'],
    traps: { ':': 'Entre la clave y el valor va otro signo.' },
    why: 'La forma es `clave = valor`.',
  },
  {
    ask: 'Un método que atienda `/` y también `/home`.',
    answer: ['@GetMapping', '(', '{', '"/"', ',', '"/home"', '}', ')'],
    extra: ['[', ']'],
    traps: { '[': 'Los varios valores van entre llaves.', ']': 'Los varios valores van entre llaves.' },
    why: 'Varios valores van entre llaves y separados por comas.',
  },
]

const tienda = `[[rc]]
public class Tienda {

    [[gm]]([[key]] = "/oferta")
    String oferta() {
        return "Oferta";
    }
}`
const tiendaGaps = {
  rc: { accept: ['@RestController'], why: 'La marca de la clase cuyos métodos entregan el contenido de la respuesta.', width: 17 },
  gm: { accept: ['@GetMapping'], why: 'La marca que apunta una ruta para las peticiones `GET`.', width: 13 },
  key: { accept: ['path', 'value'], why: 'La clave del dato: hay dos que valen.', width: 7 },
}

const files = [
  { name: 'Notas.java (com.ejemplo.tienda)', code: `@RestController\npublic class Notas {\n    @GetMapping("/notas")\n    String lista() { … }\n\n    @GetMapping({"/media", "/promedio"})\n    String media() { … }\n}` },
  { name: 'Avisos.java (com.ejemplo.tienda)', code: `public class Avisos {\n    @GetMapping("/avisos")\n    String lista() { … }\n}` },
  { name: 'Extra.java (com.ejemplo.otro)', code: `@RestController\npublic class Extra {\n    @GetMapping("/extra")\n    String extra() { … }\n}` },
]
const candidates = [
  { url: 'GET /notas', works: true, why: 'Notas es una clase marcada, y su método lleva la ruta.' },
  { url: 'GET /promedio', works: true, why: 'Un método puede atender varias rutas, las de las llaves.' },
  { url: 'GET /lista', works: false, why: 'El nombre del método no es una ruta.' },
  { url: 'GET /avisos', works: false, why: 'La clase `Avisos` no lleva marca, y Spring ni la mira.' },
  { url: 'GET /extra', works: false, why: '`com.ejemplo.otro` no cuelga del paquete de la clase principal.' },
]

const broken = [
  {
    ask: 'Escribes `@GetMaping("/x")`, con una sola `p`. ¿Qué pasa?',
    options: [
      { text: 'No compila: no sabe qué marca es', ok: true, why: 'Como `@Overide`: una marca que no existe no se puede leer.' },
      { text: 'Arranca, y la ruta da `404`', ok: false, why: 'Una marca que no existe ni llega a compilar.' },
      { text: 'Spring la corrige solo', ok: false, why: 'Spring no corrige nada: ni siquiera llega a ejecutarse.' },
    ],
  },
  {
    ask: 'Pones `@Override` sobre `String saludo()` en una clase que no cumple ninguna interfaz. ¿Qué pasa?',
    options: [
      { text: 'Compila: la marca no hace daño', ok: false, why: '`@Override` es de las que lee el compilador, y la comprueba.' },
      { text: 'No compila: no hay ningún método al que cumplir', ok: true, why: '`@Override` dice que cumple uno, y aquí no hay ninguno.' },
      { text: 'Spring lo apunta como ruta', ok: false, why: '`@Override` no es de Spring.' },
    ],
  },
  {
    ask: 'Quitas `@SpringBootApplication` de la clase principal y dejas el `main`. ¿Qué pasa?',
    options: [
      { text: 'Todo sigue igual: la marca era decorativa', ok: false, why: 'Esa marca junta tres, y una es la autoconfiguración.' },
      { text: 'No arranca: sin autoconfiguración no hay servidor web', ok: true, why: 'El servidor viene de lo que configura esa marca.' },
      { text: 'Arranca, pero sin ninguna ruta', ok: false, why: 'Sin la marca ni siquiera hay un servidor al que pedir.' },
    ],
  },
]
</script>

<template>
  <RBlock id="intro" title="Práctica" layout="center">
    <div class="text-center">
      <span class="rt-tile rt-amber rt-ink mx-auto"><AtSign class="!size-16" aria-hidden="true" /></span>
      <h1>Práctica</h1>
      <p>Ocho ejercicios. Cada uno abre el siguiente.</p>
    </div>
  </RBlock>

  <RBlock id="relate" title="Relaciona" layout="ex" gate="e1" :total="5" heading="Relaciona" kind="Cada marca con lo que es" :icon="Link2" color="violet">
    <RelateExercise :pairs="pairs" />
  </RBlock>

  <RBlock id="who" title="¿Quién la lee?" layout="ex" gate="e2" :total="5" heading="¿Quién la lee?" kind="El compilador o Spring" :icon="Search" color="green">
    <SortExercise :items="who" :choices="readers" />
  </RBlock>

  <RBlock id="reading" title="Haz de Spring" layout="ex" gate="e3" :total="3" heading="Haz de Spring" kind="Lee las marcas" :icon="SpringLogo" color="blue">
    <PredictExercise :rounds="reading" />
  </RBlock>

  <RBlock id="compiles" title="Haz de compilador" layout="ex" gate="e4" :total="4" heading="Haz de compilador" kind="¿Pasa o no pasa?" :icon="FileCheck" color="pink">
    <PredictExercise :rounds="compiles" />
  </RBlock>

  <RBlock id="map" title="El mapa de rutas" layout="ex" gate="e5" :total="5" heading="El mapa de rutas" kind="Qué contesta Spring a cada petición" :icon="Map" color="cyan">
    <RouteMapExercise note="La clase principal está en `com.ejemplo.tienda`." :files="files" :candidates="candidates" />
  </RBlock>

  <RBlock id="blocks" title="Móntalo con piezas" layout="ex" gate="e6" :total="3" heading="Móntalo con piezas" kind="Sobran algunas" :icon="Blocks" color="amber">
    <BlocksExercise :rounds="blocks" />
  </RBlock>

  <RBlock id="write" title="Escribe las marcas" layout="ex" gate="e7" :total="3" heading="Escribe las marcas" kind="Tienda atiende /oferta y contesta «Oferta»" :icon="Keyboard" color="violet">
    <GapsExercise :code="tienda" :gaps="tiendaGaps" title="Tienda.java" />
  </RBlock>

  <RBlock id="broken" title="Algo no va" layout="ex" gate="e8" :total="3" heading="Algo no va" kind="Encuentra qué pasa" :icon="Stethoscope" color="green">
    <PredictExercise :rounds="broken" />
  </RBlock>

  <RBlock id="done" title="Práctica completada" layout="center">
    <div class="text-center">
      <span class="rt-tile rt-green rt-ink mx-auto"><Flag aria-hidden="true" /></span>
      <h2>Práctica completada</h2>
      <p>Ya sabes leer las marcas de un código de Spring Boot.</p>
    </div>
    <RNext />
  </RBlock>
</template>
