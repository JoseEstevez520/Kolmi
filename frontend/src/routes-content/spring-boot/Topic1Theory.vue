<script setup>
import { ref } from 'vue'
import { Check, Clock, Code, Database, FileText, HelpCircle, Link2, Play, Settings, Wifi } from '@lucide/vue'
import RBlock from '../../components/routes/RBlock.vue'
import RNext from '../../components/routes/RNext.vue'
import QuizExercise from '../../components/routes/QuizExercise.vue'
import TaskGrid from '../../components/routes/TaskGrid.vue'
import { ChromeLogo, FirefoxLogo, JavaLogo, SpringBootLogo, SpringLogo } from '../../components/routes/logos.js'

// Topic 1, theory: why Spring Boot exists. Short blocks, one idea each, and one question at the end
// that opens the practice.
const needs = [
  { icon: Wifi, color: 'blue', text: 'Escuchar las peticiones' },
  { icon: Link2, color: 'pink', text: 'Leer qué página piden' },
  { icon: Code, color: 'violet', text: 'Elegir qué código responde' },
  { icon: FileText, color: 'cyan', text: 'Preparar la página' },
  { icon: Database, color: 'green', text: 'Guardar y leer datos' },
  { icon: Settings, color: 'amber', text: 'Dejarlo todo configurado' },
]
const ready = needs.filter((_, i) => [0, 1, 3, 4].includes(i))
const started = ref(false)
const log = ['servidor web listo', 'configuración aplicada', 'escuchando en localhost:8080']

const options = [
  { text: 'Para escribir programas en Java', ok: false, why: 'Eso es Java, el lenguaje. Spring Boot se usa encima de él.' },
  { text: 'Para no escribir desde cero lo que toda web necesita, y arrancarla fácil', ok: true, why: 'Trae hechas las tareas comunes y deja la aplicación configurada y lista para arrancar.' },
  { text: 'Para diseñar el aspecto de las páginas', ok: false, why: 'El aspecto lo dan HTML y CSS. Spring Boot se ocupa de lo que pasa detrás.' },
  { text: 'Para guardar datos dentro del navegador', ok: false, why: 'Los datos de la aplicación se guardan en el servidor, no en el navegador.' },
]
</script>

<template>
  <RBlock id="intro" title="¿Por qué existe Spring Boot?" layout="center">
    <h1>¿Por qué existe Spring Boot?</h1>
    <p>Antes de usarlo conviene saber qué problema resuelve.</p>
    <div class="mt-4 flex flex-wrap gap-2">
      <span class="rt-pill rt-amber rt-ink"><Clock aria-hidden="true" />2 minutos</span>
      <span class="rt-pill rt-green rt-ink"><Code aria-hidden="true" />Sin código</span>
    </div>
  </RBlock>

  <RBlock id="java" title="Java y las aplicaciones web" layout="split">
    <div class="rt-amber">
      <span class="rt-tile"><JavaLogo class="!size-14" /></span>
      <h2>Java y las aplicaciones web</h2>
      <p><span class="rt-w">Java</span> es un lenguaje para escribir programas.</p>
      <p>Una web también es un programa: se queda esperando a que un navegador le pida una página, y se la devuelve.</p>
    </div>
    <div class="grid gap-3">
      <div class="flex items-center gap-4 rounded-[18px] bg-bg-muted px-5 py-4">
        <span class="flex flex-none gap-2"><ChromeLogo class="size-8" /><FirefoxLogo class="size-8" /></span>
        <div>
          <div class="font-semibold">Navegador</div>
          <div class="text-label text-fg-muted">Pide una página</div>
        </div>
      </div>
      <div class="flex items-center gap-4 rounded-[18px] bg-bg-muted px-5 py-4">
        <span class="flex w-[4.5rem] flex-none justify-center"><JavaLogo class="size-11" /></span>
        <div>
          <div class="font-semibold">Tu programa en Java</div>
          <div class="text-label text-fg-muted">Espera peticiones y devuelve páginas</div>
        </div>
      </div>
    </div>
  </RBlock>

  <RBlock id="needs" title="Lo que cualquier web necesita" layout="figure">
    <h2 class="text-center">Lo que cualquier web necesita</h2>
    <TaskGrid class="mt-6" :tasks="needs" before="a mano" />
    <p class="mt-5 text-center text-fg-secondary">Sin ayuda, cada proyecto tendría que escribir todo esto desde cero.</p>
  </RBlock>

  <RBlock id="spring" title="Spring: piezas ya hechas" layout="split">
    <div class="rt-green">
      <span class="rt-tile"><SpringLogo /></span>
      <h2>Spring: piezas ya hechas</h2>
      <p><span class="rt-w">Spring</span> es un conjunto de piezas ya hechas para esas tareas.</p>
      <p>En vez de escribirlas tú, las usas. Tu parte es lo que hace <em>tu</em> aplicación.</p>
    </div>
    <TaskGrid :tasks="ready" before="a mano" after="ya hecho" columns="grid-cols-2" />
  </RBlock>

  <RBlock id="boot" title="Spring Boot: listo para arrancar" layout="figure">
    <div class="rt-green text-center">
      <span class="rt-tile mx-auto"><SpringBootLogo /></span>
      <h2>Spring Boot: listo para arrancar</h2>
      <p><span class="rt-w">Spring Boot</span> coge Spring y lo deja ya configurado, con un servidor incluido. La aplicación arranca con muy poco.</p>
      <div class="mt-6 flex flex-col items-center gap-4">
        <button
          type="button"
          class="inline-flex items-center gap-2 rounded-[14px] bg-fg px-5 py-2.5 font-semibold text-bg hover:opacity-90 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-fg"
          @click="started = true"
        ><Play class="size-4" aria-hidden="true" />Arrancar la aplicación</button>
        <div class="grid min-h-[5.5rem] w-full max-w-sm gap-1.5 rounded-[14px] bg-bg-muted px-4 py-3 text-left font-mono text-label text-fg-secondary" aria-live="polite">
          <template v-if="started">
            <span v-for="(l, i) in log" :key="l" class="flex items-center gap-2" :style="{ animation: `rt-in .35s ${i * 0.4}s both` }">
              <Check class="size-4 text-success" aria-hidden="true" />{{ l }}
            </span>
          </template>
        </div>
      </div>
    </div>
  </RBlock>

  <RBlock
    id="check"
    title="Comprueba la idea"
    layout="ex"
    gate="q1"
    :total="1"
    heading="Comprueba la idea"
    kind="Una sola respuesta es la buena"
    :icon="HelpCircle"
    color="blue"
  >
    <QuizExercise question="¿Para qué sirve Spring Boot?" :options="options" />
  </RBlock>

  <RBlock id="recap" title="Lo que te llevas" layout="center">
    <h2>Lo que te llevas</h2>
    <div class="grid gap-2">
      <div class="rt-amber flex items-center gap-4 py-2">
        <span class="rt-ico"><JavaLogo /></span>
        <span><span class="rt-w">Java</span> es el lenguaje con el que escribes la aplicación.</span>
      </div>
      <div class="rt-green flex items-center gap-4 py-2">
        <span class="rt-ico"><SpringLogo /></span>
        <span><span class="rt-w">Spring</span> trae hechas las tareas que toda web necesita.</span>
      </div>
      <div class="rt-green flex items-center gap-4 py-2">
        <span class="rt-ico"><SpringBootLogo /></span>
        <span><span class="rt-w">Spring Boot</span> lo deja configurado y listo para arrancar.</span>
      </div>
    </div>
    <RNext />
  </RBlock>
</template>

<style>
@keyframes rt-in { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
@media (prefers-reduced-motion: reduce) { [style*='rt-in'] { animation: none !important; } }
</style>
