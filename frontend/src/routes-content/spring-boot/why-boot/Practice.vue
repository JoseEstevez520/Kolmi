<script setup>
import { Blocks, Clock, Flag, Keyboard, Library, Link2, List, MailOpen, PenLine, Play, Search, Server, Settings, SlidersHorizontal, Split, Sprout } from '@lucide/vue'
import RBlock from '../../../components/routes/RBlock.vue'
import RNext from '../../../components/routes/RNext.vue'
import SortExercise from '../../../components/routes/SortExercise.vue'
import RelateExercise from '../../../components/routes/RelateExercise.vue'
import OrderExercise from '../../../components/routes/OrderExercise.vue'
import PredictExercise from '../../../components/routes/PredictExercise.vue'
import GapsExercise from '../../../components/routes/GapsExercise.vue'
import BlocksExercise from '../../../components/routes/BlocksExercise.vue'
import { SpringBootLogo, SpringLogo } from '../../../components/routes/logos.js'

const chores = [
  { text: 'Leer el texto de la petición y sacar la ruta', answer: 'done', why: 'Es igual en todas las aplicaciones web: lo hace Spring.' },
  { text: 'Decidir qué se contesta en `/saludo`', answer: 'you', why: 'Nadie más sabe qué quiere contestar tu aplicación.' },
  { text: 'Tener un servidor web esperando en el puerto', answer: 'done', why: 'Spring Boot lo trae dentro: Tomcat.' },
  { text: 'Escribir el texto que verá quien visite tu página', answer: 'you', why: 'El contenido es de tu aplicación.' },
  { text: 'Elegir versiones de librerías que encajen', answer: 'done', why: 'De eso se encargan los starters.' },
  { text: 'Decir qué ruta atiende cada trozo de tu código', answer: 'you', why: 'Spring llama a tu código, pero tienes que decirle cuándo.' },
]
const choices = [
  { id: 'done', label: 'Ya viene hecho', icon: SpringBootLogo },
  { id: 'you', label: 'Lo escribes tú', icon: PenLine },
]

const pairs = [
  { id: 'lib', term: 'Biblioteca', icon: Library, color: 'blue', desc: 'Código ya escrito que tu código llama cuando quiere', why: 'En una biblioteca quien decide cuándo se usa es tu código.' },
  { id: 'fw', term: 'Framework', icon: Settings, color: 'violet', desc: 'Trae el programa montado y llama a tu código', why: 'Esta palabra nombra un tipo de ayuda en general, no una pieza concreta.' },
  { id: 'spring', term: 'Spring', icon: SpringLogo, color: 'green', desc: 'El de Java que hace el recorrido de una petición web', why: 'Spring es el que lee la petición, llama a tu código y monta la respuesta.' },
  { id: 'boot', term: 'Spring Boot', icon: SpringBootLogo, color: 'green', desc: 'Spring con la preparación ya hecha', why: 'Spring Boot no hace otro recorrido: ahorra preparar Spring.' },
  { id: 'tomcat', term: 'Tomcat', icon: Server, color: 'cyan', desc: 'El servidor web: espera en el puerto y recibe las peticiones', why: 'Tomcat es la pieza que está en el puerto.' },
]

const startSteps = [
  { text: 'Ejecutas el programa y se empieza por `main`', color: 'amber', icon: Play, why: 'Un programa Java empieza por `main`: nada ocurre antes.' },
  { text: '`main` arranca Spring Boot', color: 'green', icon: SpringBootLogo, why: 'Es lo que hace la línea que hay dentro de `main`.' },
  { text: 'Spring Boot lo configura y arranca Tomcat', color: 'green', icon: SlidersHorizontal, why: 'Solo se puede configurar cuando Spring Boot ya está en marcha.' },
  { text: 'Tomcat espera en el puerto `8080`', color: 'cyan', icon: Clock, why: 'Para esperar, antes tiene que haber arrancado.' },
  { text: 'Llega `GET /saludo` y Spring llama a tu código', color: 'blue', icon: Split, why: 'Una petición solo se puede recibir cuando ya hay algo esperando.' },
  { text: 'Lo que entrega tu código viaja en la respuesta', color: 'pink', icon: MailOpen, why: 'No hay resultado hasta que tu código se ha ejecutado.' },
]

const settings = [
  {
    ask: '`application.properties` está vacío. ¿En qué dirección contesta la ruta `/saludo`?',
    options: [
      { text: '`http://localhost:8080/saludo`', ok: true, why: 'Sin ajustes se usan los valores por defecto, y el puerto es el `8080`.' },
      { text: '`http://localhost/saludo`', ok: false, why: 'Sin puerto escrito, el navegador usa el habitual de `http`, el `80`, y Spring Boot no espera ahí por defecto.' },
      { text: '`http://localhost:9000/saludo`', ok: false, why: 'Nadie ha pedido ese puerto.' },
    ],
  },
  {
    ask: '¿Y ahora?',
    code: 'server.port=9000',
    lang: 'props',
    file: 'application.properties',
    options: [
      { text: '`http://localhost:8080/saludo`', ok: false, why: 'El valor por defecto deja de usarse en cuanto das otro.' },
      { text: '`http://localhost:9000/saludo`', ok: true, why: 'Tu ajuste manda sobre el valor por defecto.' },
      { text: '`http://localhost:8080/9000/saludo`', ok: false, why: 'El puerto no forma parte de la ruta: va después de los dos puntos.' },
    ],
  },
  {
    ask: 'Con este ajuste, abres `http://localhost:8080/saludo`. ¿Qué ves?',
    code: 'server.port=3000',
    lang: 'props',
    file: 'application.properties',
    options: [
      { text: '«Hola»', ok: false, why: 'Fíjate en el puerto de la dirección y en el del ajuste.' },
      { text: 'Un `404`', ok: false, why: 'Un `404` lo envía un programa que ha recibido la petición.' },
      { text: 'Que no se puede conectar', ok: true, why: 'En el `8080` ya no espera nadie: tu aplicación está en el `3000`.' },
    ],
  },
]

const app = `@GetMapping("/hola")
String hola() {
    return "Buenas";
}

@GetMapping("/fin")
String fin() {
    return "Hasta luego";
}`
const reading = [
  {
    ask: 'Un trozo de una aplicación que espera en el `8080`. Llega `GET /fin`. ¿Qué se contesta?',
    code: app,
    options: [
      { text: '`Buenas`', ok: false, why: 'Ese texto lo entrega el código de otra ruta. Mira la marca que hay encima de cada trozo.' },
      { text: '`Hasta luego`', ok: true, why: 'Debajo de `@GetMapping("/fin")` está el código que entrega ese texto.' },
      { text: '`fin`', ok: false, why: 'Se contesta lo que entrega `return`, no el nombre que lleva el trozo de código.' },
    ],
  },
  {
    ask: 'Con la misma aplicación, llega `GET /saludo`.',
    code: app,
    options: [
      { text: 'Un `404`', ok: true, why: 'Ninguna marca atiende `/saludo`.' },
      { text: '`Buenas`, que es un saludo', ok: false, why: 'Spring no adivina por el significado: compara la ruta con la de cada marca.' },
      { text: 'Que no se puede conectar', ok: false, why: 'La aplicación está en marcha en ese puerto y recibe la petición.' },
    ],
  },
  {
    ask: 'Llega `GET /hola`. Spring ejecuta el código correcto. ¿Quién lo ha llamado?',
    code: app,
    options: [
      { text: 'Tú, desde `main`', ok: false, why: '`main` arranca Spring Boot y no llama a este código.' },
      { text: 'Spring', ok: true, why: 'Es un framework: él llama a tu código cuando llega su ruta.' },
      { text: 'El navegador, directamente', ok: false, why: 'El navegador solo envía un mensaje. No puede ejecutar código de tu aplicación.' },
    ],
  },
]

const write = `@GetMapping("[[route]]")
String adios() {
    [[ret]] "[[text]]";
}`
const writeGaps = {
  route: { accept: ['/adios', 'adios'], why: 'La ruta que se pide, `/adios`, escrita sin tildes.', width: 10 },
  ret: { accept: ['return'], why: 'La palabra que entrega un resultado.', width: 9 },
  text: { accept: ['Hasta luego'], why: 'El texto que pide el enunciado, tal cual. Las mayúsculas cuentan.', width: 14 },
}

const pieces = [
  {
    ask: 'Monta la línea de `application.properties` para que la aplicación espere en el puerto `9090`.',
    answer: ['server.port', '=', '9090'],
    extra: ['port', ':', '8080'],
    traps: { port: 'El ajuste tiene un nombre completo, que empieza diciendo de qué parte es.', ':': 'En este fichero el nombre y el valor se separan con otro signo.', 8080: 'Ese es el valor por defecto, y quieres otro.' },
    why: 'La forma es `nombre=valor`.',
  },
  {
    ask: 'Monta la marca para que un código atienda `GET /precios`.',
    answer: ['@', 'GetMapping', '(', '"/precios"', ')'],
    extra: ['getmapping', '"precios/"'],
    traps: { getmapping: 'Java distingue mayúsculas de minúsculas.', '"precios/"': 'Esa ruta acaba en una barra: no es `/precios`.' },
    why: 'Empieza por `@`, y la ruta va entre comillas dentro de los paréntesis.',
  },
]
</script>

<template>
  <RBlock id="intro" title="Práctica" layout="center">
    <div class="text-center">
      <SpringBootLogo class="mx-auto mb-5 !size-16" />
      <h1>Práctica</h1>
      <p>Siete ejercicios. Cada uno abre el siguiente.</p>
    </div>
  </RBlock>

  <RBlock id="who" title="¿Quién lo hace?" layout="ex" gate="e1" :total="6" heading="¿Quién lo hace?" kind="En una aplicación con Spring Boot" :icon="Sprout" color="green">
    <SortExercise :items="chores" :choices="choices" />
  </RBlock>

  <RBlock id="relate" title="Relaciona" layout="ex" gate="e2" :total="5" heading="Relaciona" kind="Cada palabra con lo que es" :icon="Link2" color="violet">
    <RelateExercise :pairs="pairs" />
  </RBlock>

  <RBlock id="order" title="Del arranque a la respuesta" layout="ex" gate="e3" :total="1" heading="Del arranque a la respuesta" kind="Ordena lo que pasa" :icon="List" color="pink">
    <OrderExercise :steps="startSteps" explanation="`main` arranca Spring Boot, este configura y arranca Tomcat, Tomcat espera y, cuando llega una petición, Spring llama a tu código." />
  </RBlock>

  <RBlock id="setting" title="¿Dónde está la aplicación?" layout="ex" gate="e4" :total="3" heading="¿Dónde está la aplicación?" kind="Mira el ajuste" :icon="SlidersHorizontal" color="cyan">
    <PredictExercise :rounds="settings" />
  </RBlock>

  <RBlock id="read" title="Haz de Spring" layout="ex" gate="e5" :total="3" heading="Haz de Spring" kind="Qué pasa con cada petición" :icon="Search" color="blue">
    <PredictExercise :rounds="reading" />
  </RBlock>

  <RBlock id="write" title="Tu primera ruta" layout="ex" gate="e6" :total="3" heading="Tu primera ruta" kind="Al pedir /adios se contesta «Hasta luego»" :icon="Keyboard" color="amber">
    <GapsExercise :code="write" :gaps="writeGaps" />
  </RBlock>

  <RBlock id="blocks" title="Móntalo con piezas" layout="ex" gate="e7" :total="2" heading="Móntalo con piezas" kind="Sobran algunas" :icon="Blocks" color="violet">
    <BlocksExercise :rounds="pieces" />
  </RBlock>

  <RBlock id="done" title="Práctica completada" layout="center">
    <div class="text-center">
      <span class="rt-tile rt-green rt-ink mx-auto"><Flag aria-hidden="true" /></span>
      <h2>Práctica completada</h2>
      <p>Ya sabes qué quita cada pieza y has escrito tu primera ruta.</p>
    </div>
    <RNext />
  </RBlock>
</template>
