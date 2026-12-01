<script setup>
import { Flag, Keyboard, List, Link2, Server, Sprout } from '@lucide/vue'
import RBlock from '../../components/routes/RBlock.vue'
import RNext from '../../components/routes/RNext.vue'
import SortExercise from '../../components/routes/SortExercise.vue'
import RelateExercise from '../../components/routes/RelateExercise.vue'
import OrderExercise from '../../components/routes/OrderExercise.vue'
import { ChromeLogo, JavaLogo, SpringBootLogo, SpringLogo } from '../../components/routes/logos.js'

// Topic 1, practice: three exercises, each alone on its screen, each opening the next.
const sortItems = [
  { text: 'Arrancar un servidor web', answer: 'boot', why: 'Spring Boot trae el servidor incluido: la aplicación lo arranca sola.' },
  { text: 'Decidir qué se enseña en la dirección /saludo', answer: 'tu', why: 'Eso es lo que hace tu aplicación: lo escribes tú.' },
  { text: 'Escuchar las peticiones del navegador', answer: 'boot', why: 'Es una tarea común de toda web, y ya viene hecha.' },
  { text: 'Escribir el texto de tu página', answer: 'tu', why: 'El contenido es tuyo: ninguna herramienta sabe qué quieres decir.' },
]
const sortChoices = [
  { id: 'boot', label: 'Spring Boot', icon: SpringBootLogo },
  { id: 'tu', label: 'Lo escribes tú', icon: Keyboard },
]
const pairs = [
  { id: 'java', term: 'Java', icon: JavaLogo, color: 'amber', desc: 'Un lenguaje para escribir programas' },
  { id: 'spring', term: 'Spring', icon: SpringLogo, color: 'blue', desc: 'Piezas ya hechas para las tareas de una web' },
  { id: 'boot', term: 'Spring Boot', icon: SpringBootLogo, color: 'green', desc: 'Spring ya configurado y listo para arrancar' },
  { id: 'web', term: 'Aplicación web', icon: Server, color: 'violet', desc: 'Un programa que espera peticiones y devuelve páginas' },
]
const steps = [
  { text: 'Escribes tu código en Java', color: 'amber', icon: JavaLogo, why: 'Sin tu código no hay aplicación: es lo primero.' },
  { text: 'Spring Boot arranca el servidor ya configurado', color: 'green', icon: SpringBootLogo, why: 'Con tu código listo, Spring Boot pone en marcha el servidor.' },
  { text: 'La aplicación queda esperando peticiones', color: 'violet', icon: Server, why: 'Solo cuando está en marcha puede esperar a que alguien pida algo.' },
  { text: 'Un navegador pide una página y la recibe', color: 'blue', icon: ChromeLogo, why: 'Es lo último: hace falta una aplicación que ya esté esperando.' },
]
</script>

<template>
  <RBlock id="intro" title="Práctica" layout="center">
    <h1>Práctica</h1>
    <p>Tres ejercicios sobre lo que acabas de ver. Cada uno abre el siguiente.</p>
    <div class="mt-4 flex flex-wrap gap-2">
      <span class="rt-pill rt-violet rt-ink"><List aria-hidden="true" />3 ejercicios</span>
    </div>
  </RBlock>

  <RBlock id="who" title="¿Quién lo hace?" layout="ex" gate="e1" :total="4" heading="¿Quién lo hace?" kind="Decide si lo hace Spring Boot o lo escribes tú" :icon="Sprout" color="green">
    <SortExercise :items="sortItems" :choices="sortChoices" />
  </RBlock>

  <RBlock id="relate" title="Relaciona" layout="ex" gate="e2" :total="4" heading="Relaciona" kind="Une cada palabra con lo que significa" :icon="Link2" color="violet">
    <RelateExercise :pairs="pairs" />
  </RBlock>

  <RBlock id="order" title="Ordena" layout="ex" gate="e3" :total="4" heading="Ordena" kind="Del código a una página que se ve en el navegador" :icon="List" color="pink">
    <OrderExercise
      :steps="steps"
      explanation="Primero tu código, luego Spring Boot arranca la aplicación, después espera y, por último, el navegador pide."
    />
  </RBlock>

  <RBlock id="done" title="Práctica completada" layout="center">
    <span class="rt-tile rt-green rt-ink"><Flag aria-hidden="true" /></span>
    <h2>Práctica completada</h2>
    <p>Ya sabes para qué sirve Spring Boot.</p>
    <RNext />
  </RBlock>
</template>
