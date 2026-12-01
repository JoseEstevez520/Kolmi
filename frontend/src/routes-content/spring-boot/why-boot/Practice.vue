<script setup>
import { Flag, Link2, PenLine, Search, SlidersHorizontal, Sprout, Library, Settings, Sparkles, Package, Waypoints } from '@lucide/vue'
import RBlock from '../../../components/routes/RBlock.vue'
import RNext from '../../../components/routes/RNext.vue'
import SortExercise from '../../../components/routes/SortExercise.vue'
import RelateExercise from '../../../components/routes/RelateExercise.vue'
import PredictExercise from '../../../components/routes/PredictExercise.vue'
import { SpringBootLogo, SpringLogo } from '../../../components/routes/logos.js'

const chores = [
  { text: 'Leer la petición y sacar la ruta', answer: 'done', why: 'Es igual en todas las aplicaciones web: lo hace Spring.' },
  { text: 'Decir que la ruta `/adios` la atiende un trozo de tu código', answer: 'you', why: 'Spring llama a tu código, pero tienes que decirle cuándo.' },
  { text: 'Tener un servidor web esperando en el puerto', answer: 'done', why: 'Spring Boot lo trae dentro de tu aplicación.' },
  { text: 'Escribir el texto «Hasta luego»', answer: 'you', why: 'El contenido es de tu aplicación: nadie más sabe qué quieres contestar.' },
  { text: 'Elegir versiones de librerías que encajen', answer: 'done', why: 'De eso se encargan los starters.' },
  { text: 'Montar la respuesta con lo que entrega tu código', answer: 'done', why: 'Spring coge lo que sale de tu código y lo envía como respuesta.' },
]
const choices = [
  { id: 'done', label: 'Ya viene hecho', icon: SpringBootLogo },
  { id: 'you', label: 'Lo escribes tú', icon: PenLine },
]

const pairs = [
  { id: 'lib', term: 'Biblioteca', icon: Library, color: 'blue', desc: 'Código ya escrito que tu código llama cuando quiere', why: 'En una biblioteca quien decide cuándo se usa es tu código.' },
  { id: 'fw', term: 'Framework', icon: Settings, color: 'violet', desc: 'Trae el programa montado y llama a tu código', why: 'Esta palabra nombra un tipo de ayuda en general, no una pieza concreta.' },
  { id: 'spring', term: 'Spring', icon: SpringLogo, color: 'green', desc: 'Un framework de Java que hace el recorrido de una petición web', why: 'Spring es el que lee la petición, llama a tu código y monta la respuesta.' },
  { id: 'boot', term: 'Spring Boot', icon: SpringBootLogo, color: 'green', desc: 'Spring con la preparación ya hecha', why: 'Spring Boot no hace otro recorrido: ahorra preparar Spring.' },
  { id: 'starter', term: 'Starter', icon: Package, color: 'cyan', desc: 'Pides un tipo de aplicación y llega el grupo de librerías, en versiones que encajan', why: 'Es la parte de Spring Boot que elige las librerías por ti.' },
  { id: 'default', term: 'Valor por defecto', icon: Sparkles, color: 'amber', desc: 'Lo que se usa si tú no dices otra cosa', why: 'Se puede cambiar: en cuanto das otro valor, manda el tuyo.' },
]

const who = [
  {
    ask: 'Tu código llama a otro ya escrito por alguien, justo cuando lo necesita. ¿Qué es ese otro código?',
    options: [
      { text: 'Una biblioteca', ok: true, why: 'En una biblioteca eres tú quien la llama, cuando quieres.' },
      { text: 'Un framework', ok: false, why: 'En un framework es al revés: él llama a tu código.' },
      { text: 'Un valor por defecto', ok: false, why: 'Un valor por defecto es un ajuste, no código que se llama.' },
    ],
  },
  {
    ask: 'Tú solo escribes qué contesta cada ruta. No hay ninguna línea tuya que ejecute ese código: llega una petición y se ejecuta. ¿Quién lo llama?',
    options: [
      { text: 'El navegador', ok: false, why: 'El navegador solo envía un mensaje. No ejecuta código de tu aplicación.' },
      { text: 'Tú, desde `main`', ok: false, why: '`main` solo arranca Spring Boot.' },
      { text: 'El framework', ok: true, why: 'Eso es un framework: tú escribes qué, y él decide cuándo.' },
    ],
  },
  {
    ask: 'Una aplicación web necesita un servidor web, librerías en versiones que encajen y ajustes. ¿Con cuál de estas tres ayudas queda casi todo preparado?',
    options: [
      { text: 'Solo Java', ok: false, why: 'Con solo Java tienes que preparar y escribir todo.' },
      { text: 'Spring', ok: false, why: 'Spring hace el recorrido de la petición, pero el servidor, las librerías y los ajustes los preparas tú.' },
      { text: 'Spring Boot', ok: true, why: 'Trae el servidor dentro, los starters y los valores por defecto.' },
    ],
  },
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
</script>

<template>
  <RBlock id="intro" title="Práctica" layout="center">
    <div class="text-center">
      <SpringBootLogo class="mx-auto mb-5 !size-16" />
      <h1>Práctica</h1>
      <p>Cinco ejercicios. Cada uno abre el siguiente.</p>
    </div>
  </RBlock>

  <RBlock id="who" title="¿Quién lo hace?" layout="ex" gate="e1" :total="6" heading="¿Quién lo hace?" kind="Quieres que `/adios` conteste «Hasta luego»" :icon="Sprout" color="green">
    <SortExercise :items="chores" :choices="choices" />
  </RBlock>

  <RBlock id="relate" title="Relaciona" layout="ex" gate="e2" :total="6" heading="Relaciona" kind="Cada palabra con lo que es" :icon="Link2" color="violet">
    <RelateExercise :pairs="pairs" />
  </RBlock>

  <RBlock id="calls" title="Quién llama a quién" layout="ex" gate="e3" :total="3" heading="Quién llama a quién" kind="Tres situaciones" :icon="Waypoints" color="pink">
    <PredictExercise :rounds="who" />
  </RBlock>

  <RBlock id="setting" title="¿Dónde está la aplicación?" layout="ex" gate="e4" :total="3" heading="¿Dónde está la aplicación?" kind="Mira el ajuste" :icon="SlidersHorizontal" color="cyan">
    <PredictExercise :rounds="settings" />
  </RBlock>

  <RBlock id="read" title="Haz de Spring" layout="ex" gate="e5" :total="3" heading="Haz de Spring" kind="Qué pasa con cada petición" :icon="Search" color="blue">
    <PredictExercise :rounds="reading" />
  </RBlock>

  <RBlock id="done" title="Práctica completada" layout="center">
    <div class="text-center">
      <span class="rt-tile rt-green rt-ink mx-auto"><Flag aria-hidden="true" /></span>
      <h2>Práctica completada</h2>
      <p>Ya sabes qué quita cada pieza y qué sigue siendo tuyo.</p>
    </div>
    <RNext />
  </RBlock>
</template>
