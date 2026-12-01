<script setup>
import { BookOpen, CircleHelp, Globe } from '@lucide/vue'
import RBlock from '../../../components/routes/RBlock.vue'
import RNext from '../../../components/routes/RNext.vue'
import RScene from '../../../components/routes/RScene.vue'
import RText from '../../../components/routes/RText.vue'
import QuizExercise from '../../../components/routes/QuizExercise.vue'
import ClientServerFigure from './ClientServerFigure.vue'
import UrlFigure from './UrlFigure.vue'
import MessagesFigure from './MessagesFigure.vue'
import RouterFigure from './RouterFigure.vue'
import LiveFigure from './LiveFigure.vue'

// «Qué hace una aplicación web»: who asks and who answers, what an address says, what travels,
// and how the application picks what to run.
const roles = [
  'Abres una página en el **navegador|blue**: el programa para ver webs, como Chrome o Firefox.',
  'La página no está en tu navegador. La tiene otro programa, siempre en marcha y **esperando**: el **servidor|violet**. (También se llama así al ordenador donde está en marcha.)',
  'El navegador le envía un mensaje diciendo qué quiere. Es la **petición|blue**.',
  'El servidor contesta con otro mensaje, la **respuesta|pink**. El navegador la dibuja y ves la página.',
  'Y vuelve a esperar. Una **aplicación web** es eso: un programa que espera peticiones y contesta a cada una, vengan de quien vengan.',
]
const address = [
  'Lo que escribes en la barra del navegador es una **dirección**, o **URL**. Cada parte dice una cosa.',
  '`http` es **HTTP**: las reglas que siguen el navegador y el servidor para escribirse esos mensajes.',
  'Esta parte dice **a qué ordenador|amber** va. `localhost` significa «este mismo ordenador»: el tuyo, donde probarás tus aplicaciones.',
  'En un ordenador puede haber varios programas esperando. El **puerto|cyan** es el número que dice **a cuál** va la petición.',
  'La **ruta|violet** es lo que le pides a ese programa. Si no escribes ninguna, la ruta es `/`.',
  'En muchas webs no ves el puerto: si es el habitual (80 con `http`, 443 con `https`) no se escribe. `https` es HTTP con los mensajes protegidos.',
]
const messages = [
  'Esos mensajes son **texto**. Así es, recortada, la petición que sale al abrir `http://localhost:8080/saludo`.',
  '`GET` es el **método**: qué quieres hacer. `GET` significa «dame esto», y es lo que usa el navegador cuando escribes una dirección. Después va la ruta.',
  'La respuesta empieza por un número que dice cómo ha ido: el **código de estado|pink**. `200` es «todo bien».',
  'Después va el **contenido**, y una línea que dice de qué clase es. Aquí es **HTML**, el lenguaje de las páginas: texto con etiquetas. `<h1>` marca un título.',
  'El navegador lee ese HTML y lo **dibuja**. Tú ves un título que dice «Hola», no las etiquetas.',
]
const inside = [
  'Dentro, tu aplicación tiene código preparado para **unas rutas concretas**. Esta tiene tres: `/`, `/saludo` y `/hora`.',
  'Llega una petición. La aplicación mira su **ruta|violet** y busca el código que le toca.',
  'Lo **ejecuta**, y lo que sale viaja en la **respuesta|pink**, con un `200`.',
  'Si piden una ruta que nadie atiende, la aplicación contesta igual, pero con un `404`: **no encontrado**.',
  'Otra cosa muy distinta: si en ese puerto **no hay ningún programa esperando**, no llega ninguna respuesta, ni siquiera un código de estado. El navegador solo puede decir que no se conecta.',
]
const options = [
  { text: 'No hay ningún programa esperando en el puerto `8080`', ok: false, why: 'Entonces no habría respuesta ni código. Ese `404` lo ha enviado alguien.' },
  { text: 'La aplicación ha recibido la petición, pero no tiene código para la ruta `/precios`', ok: true, why: 'Eso dice un `404`: te han contestado que lo que pides no está.' },
  { text: 'El navegador no ha llegado a enviar la petición', ok: false, why: 'El `404` es una respuesta, y solo hay respuesta si antes hubo petición.' },
  { text: 'Todo ha ido bien y la página está vacía', ok: false, why: 'Cuando todo va bien, el código de estado es `200`.' },
]
const recap = [
  'El navegador envía una **petición|blue** y el servidor devuelve una **respuesta|pink**.',
  'La dirección dice el ordenador, el **puerto|cyan** (a qué programa) y la **ruta|violet** (qué le pides).',
  'La aplicación elige por la ruta qué código ejecutar. La respuesta lleva un código, como `200` o `404`, y un contenido.',
]
</script>

<template>
  <RBlock id="intro" title="Qué hace una aplicación web" layout="center">
    <div class="text-center">
      <span class="rt-tile rt-blue rt-ink mx-auto"><Globe class="!size-24" aria-hidden="true" /></span>
      <h1>Qué hace una aplicación web</h1>
      <p>Lo que pasa desde que escribes una dirección hasta que ves la página.</p>
    </div>
  </RBlock>

  <RScene id="roles" title="Uno pide y otro responde" :says="roles" v-slot="{ step }">
    <ClientServerFigure :step="step" />
  </RScene>

  <RScene id="address" title="La dirección, por partes" :says="address" v-slot="{ step }">
    <UrlFigure :step="step" />
  </RScene>

  <RScene id="messages" title="Lo que de verdad se envía" :says="messages" v-slot="{ step }">
    <MessagesFigure :step="step" />
  </RScene>

  <RScene id="inside" title="Dentro de la aplicación" :says="inside" v-slot="{ step }">
    <RouterFigure :step="step" />
  </RScene>

  <RBlock id="live" title="Una respuesta que cambia" layout="figure">
    <h2 class="text-center">Una respuesta que cambia</h2>
    <p class="text-center">La respuesta no tiene por qué estar escrita de antemano: la aplicación <strong>ejecuta código</strong> en cada petición. Pruébalo.</p>
    <LiveFigure class="mt-5" />
  </RBlock>

  <RBlock id="check" title="Comprueba la idea" layout="ex" gate="q1" :total="1" heading="Comprueba la idea" kind="Una sola respuesta es la buena" :icon="CircleHelp" color="blue">
    <QuizExercise question="Abres `http://localhost:8080/precios` y ves un `404`. ¿Qué ha pasado?" :options="options" />
  </RBlock>

  <RBlock id="recap" title="Lo que te llevas" layout="center">
    <span class="rt-tile"><BookOpen class="rt-blue rt-ink !size-11" aria-hidden="true" /></span>
    <h2>Lo que te llevas</h2>
    <ul class="grid gap-3">
      <li v-for="r in recap" :key="r" class="text-lg leading-relaxed text-fg-secondary"><RText :text="r" /></li>
    </ul>
    <RNext />
  </RBlock>
</template>
