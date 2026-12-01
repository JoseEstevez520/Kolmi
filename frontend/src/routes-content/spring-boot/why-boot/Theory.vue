<script setup>
import { BookOpen, CircleHelp } from '@lucide/vue'
import RBlock from '../../../components/routes/RBlock.vue'
import RNext from '../../../components/routes/RNext.vue'
import RScene from '../../../components/routes/RScene.vue'
import RText from '../../../components/routes/RText.vue'
import QuizExercise from '../../../components/routes/QuizExercise.vue'
import { SpringBootLogo } from '../../../components/routes/logos.js'
import ByHandFigure from './ByHandFigure.vue'
import FrameworkFigure from './FrameworkFigure.vue'
import SpringFigure from './SpringFigure.vue'
import SetupFigure from './SetupFigure.vue'
import RunFigure from './RunFigure.vue'
import PortFigure from './PortFigure.vue'
import BuildFigure from './BuildFigure.vue'

// «¿Por qué existe Spring Boot?»: what Java alone leaves to you, what a framework is, what
// Spring does, what it still asked of you, and what Spring Boot settles.
const byHand = [
  'Ya sabes dos cosas: **Java|amber** sirve para escribir programas, y una aplicación web es un programa que espera peticiones y contesta. ¿Con Java basta?',
  'Se puede, pero te toca escribir el recorrido entero. Primero, **esperar** en un puerto.',
  'Después **leer** el texto de cada petición, y sacar de él el método y la ruta.',
  'Y **elegir** el código de esa ruta y **montar** la respuesta, con su código de estado y su contenido. Para muchas peticiones a la vez.',
  'De todo eso, **lo tuyo|amber** es una parte pequeña: qué contestar en cada ruta. Lo demás es igual en casi todas las aplicaciones web.',
]
const framework = [
  'Lo que es igual para todos, alguien ya lo ha escrito. Una forma de aprovecharlo es una **biblioteca|blue** (también se dice **librería**): **tu código la llama**, o sea, la pone en marcha cuando quiere.',
  'Un **framework|green** va más lejos: trae el programa ya montado, y es **él quien llama a tu código**.',
  'Tú rellenas los huecos. Escribes **qué** hacer, y el framework decide **cuándo** se ejecuta.',
]
const spring = [
  '**Spring|green** es un framework de Java. Para una web, trae hecho casi todo el recorrido.',
  'Llega una petición, y Spring **la lee** y saca la ruta.',
  'Busca cuál de tus trozos de código atiende esa ruta y **lo llama**.',
  'Coge lo que sale de tu código y **monta la respuesta**.',
  'A ti te queda decir **qué ruta** atiende cada trozo de código y **qué contesta**.',
]
const setup = [
  'Spring hacía mucho, pero antes de arrancar había que **prepararlo todo**.',
  'Un **servidor web**: la pieza que de verdad espera en el puerto y recibe las peticiones. Hay que elegir uno y **instalarlo aparte**.',
  'Las **librerías** que hacían falta, cada una en una **versión** concreta (van numeradas, como Java) que encajara con las demás.',
  'Y **configurar** cada pieza: darle los ajustes que dicen cómo comportarse. Casi todos los proyectos acababan poniendo lo mismo.',
]
const boot = [
  '**Spring Boot|green** es Spring con esa preparación **ya hecha**. No lo sustituye: por debajo sigue trabajando Spring.',
  '**Servidor incluido**: el servidor web va dentro de tu aplicación. Ejecutas tu programa y ya está esperando.',
  '**Starters**: pides «quiero hacer una web» y llega de una vez el grupo de librerías, en versiones que encajan.',
  '**Autoconfiguración**: mira lo que has añadido y lo configura con **valores por defecto**, los que se usan si tú no dices otra cosa.',
]
const run = [
  'Esto es una aplicación web **entera** con Spring Boot. Solo faltan las primeras líneas, que traen las piezas de Spring que usa.',
  'Como todo programa Java, empieza por `main`. Su única línea **arranca Spring Boot**.',
  'Spring Boot lo configura todo y **arranca el servidor web**, que se queda esperando en el puerto **8080|cyan**.',
  'Las líneas con `@` son **marcas que Spring lee**. Esta le dice: cuando pidan `/saludo` con `GET`, llama a lo que hay debajo.',
  'Llega la petición y Spring llama a ese código. `return` entrega un resultado: el texto `Hola`, que viaja en la **respuesta|pink**.',
  'Las otras dos marcas dicen que esta clase arranca la aplicación y que lo que entrega su código **es** el contenido de la respuesta.',
]
const options = [
  { text: 'Un lenguaje nuevo, más fácil que Java', ok: false, why: 'Con Spring Boot sigues escribiendo Java.' },
  { text: 'La preparación ya hecha: servidor incluido, starters y valores por defecto', ok: true, why: 'Eso es lo que añade. El trabajo de la web lo sigue haciendo Spring.' },
  { text: 'Decide él qué contesta cada ruta de tu aplicación', ok: false, why: 'Eso es justo lo tuyo: lo escribes tú.' },
  { text: 'Cambia Spring por otro framework distinto', ok: false, why: 'No lo sustituye: por debajo sigue siendo Spring.' },
]
const recap = [
  'Con Java solo, tendrías que escribir todo el recorrido de una petición.',
  '**Spring|green** es un framework: hace ese recorrido y **llama a tu código**.',
  '**Spring Boot|green** deja Spring preparado: servidor incluido, starters y valores por defecto que puedes cambiar.',
]
</script>

<template>
  <RBlock id="intro" title="¿Por qué existe Spring Boot?" layout="center">
    <div class="text-center">
      <SpringBootLogo class="mx-auto mb-6 !size-24" />
      <h1>¿Por qué existe Spring Boot?</h1>
      <p>Qué te toca escribir sin ayuda, qué quita Spring y qué quita Spring Boot.</p>
    </div>
  </RBlock>

  <RScene id="byhand" title="Una web solo con Java" :says="byHand" v-slot="{ step }">
    <ByHandFigure :step="step" />
  </RScene>

  <RScene id="framework" title="Quién llama a quién" :says="framework" v-slot="{ step }">
    <FrameworkFigure :step="step" />
  </RScene>

  <RScene id="spring" title="Spring" :says="spring" v-slot="{ step }">
    <SpringFigure :step="step" />
  </RScene>

  <RScene id="setup" title="Lo que Spring todavía pedía" :says="setup" v-slot="{ step }">
    <SetupFigure :focus="step - 1" />
  </RScene>

  <RScene id="boot" title="Spring Boot" :says="boot" v-slot="{ step }">
    <SetupFigure :solved="step" :focus="step - 1" />
  </RScene>

  <RBlock id="build" title="Cuánto te toca" layout="figure">
    <h2 class="text-center">Cuánto te toca</h2>
    <p class="text-center">Cambia entre las tres formas y mira qué sigue siendo tuyo.</p>
    <BuildFigure class="mt-5" />
  </RBlock>

  <RScene id="run" title="Una aplicación, arrancando" :says="run" v-slot="{ step }">
    <RunFigure :step="step" />
  </RScene>

  <RBlock id="setting" title="Cambiar un ajuste" layout="figure">
    <h2 class="text-center">Cambiar un ajuste</h2>
    <p class="text-center"><RText text="Un valor por defecto se cambia en el fichero `application.properties`: una línea por ajuste, `nombre=valor`. Prueba con el puerto, `server.port`." /></p>
    <PortFigure class="mt-5" />
  </RBlock>

  <RBlock id="check" title="Comprueba la idea" layout="ex" gate="q1" :total="1" heading="Comprueba la idea" kind="Una sola respuesta es la buena" :icon="CircleHelp" color="blue">
    <QuizExercise question="¿Qué añade Spring Boot a Spring?" :options="options" />
  </RBlock>

  <RBlock id="recap" title="Lo que te llevas" layout="center">
    <span class="rt-tile"><BookOpen class="rt-green rt-ink !size-11" aria-hidden="true" /></span>
    <h2>Lo que te llevas</h2>
    <ul class="grid gap-3">
      <li v-for="r in recap" :key="r" class="text-lg leading-relaxed text-fg-secondary"><RText :text="r" /></li>
    </ul>
    <RNext />
  </RBlock>
</template>
