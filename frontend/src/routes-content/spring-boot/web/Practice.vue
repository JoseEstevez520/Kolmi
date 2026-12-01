<script setup>
import { AppWindow, Flag, FileCode2, Globe, Keyboard, Link2, List, MailOpen, MonitorPlay, Send, Server, Split, Zap } from '@lucide/vue'
import RBlock from '../../../components/routes/RBlock.vue'
import RNext from '../../../components/routes/RNext.vue'
import OrderExercise from '../../../components/routes/OrderExercise.vue'
import SortExercise from '../../../components/routes/SortExercise.vue'
import PredictExercise from '../../../components/routes/PredictExercise.vue'
import GapsExercise from '../../../components/routes/GapsExercise.vue'
import UrlPartsExercise from './UrlPartsExercise.vue'
import TryAppExercise from './TryAppExercise.vue'

const urls = [
  {
    ask: '¿Qué parte dice **a qué programa** del ordenador va la petición?',
    scheme: 'http', host: 'localhost', port: '8080', path: '/productos', answer: 'port',
    why: {
      scheme: 'Esa parte nombra las reglas con las que se escriben los mensajes.',
      host: 'Esa parte elige el ordenador, y en un ordenador puede haber varios programas esperando.',
      path: 'Eso es lo que se le pide al programa, una vez elegido.',
    },
  },
  {
    ask: '¿Qué parte es **lo que le pides** a la aplicación?',
    scheme: 'http', host: 'localhost', port: '9000', path: '/notas', answer: 'path',
    why: {
      scheme: 'Esas son las reglas de los mensajes, iguales pidas lo que pidas.',
      host: 'Esa parte elige el ordenador.',
      port: 'Ese número elige el programa, no lo que se le pide.',
    },
  },
  {
    ask: '¿Qué parte dice **a qué ordenador** va?',
    scheme: 'https', host: 'example.com', path: '/contacto', answer: 'host',
    why: {
      scheme: 'Eso es HTTP con los mensajes protegidos.',
      path: 'Eso es lo que se pide cuando la petición ya ha llegado.',
    },
  },
  {
    ask: 'En esta no se ve el puerto. ¿Qué parte permite saber cuál es el **habitual**?',
    scheme: 'https', host: 'example.com', path: '/horario', answer: 'scheme',
    why: {
      host: 'El ordenador puede ser cualquiera: no decide el puerto habitual.',
      path: 'La ruta se mira cuando la petición ya ha llegado al programa.',
    },
  },
]

const journey = [
  { text: 'Escribes una dirección en el navegador', color: 'blue', icon: Keyboard, why: 'Hasta que no hay dirección, el navegador no sabe qué pedir ni a quién.' },
  { text: 'El navegador envía la petición', color: 'blue', icon: Send, why: 'La petición sale en cuanto el navegador sabe la dirección.' },
  { text: 'La aplicación mira la ruta', color: 'violet', icon: Split, why: 'Solo puede mirarla cuando la petición ha llegado, y la necesita para elegir el código.' },
  { text: 'Ejecuta el código que le toca a esa ruta', color: 'violet', icon: Zap, why: 'Primero hay que saber la ruta para elegir el código.' },
  { text: 'Envía la respuesta con un código de estado', color: 'pink', icon: MailOpen, why: 'La respuesta sale de lo que ha hecho el código.' },
  { text: 'El navegador dibuja el HTML', color: 'green', icon: MonitorPlay, why: 'Para dibujarlo, antes tiene que haber llegado.' },
]

const messages = [
  { text: 'Lleva el método `GET`', answer: 'req', why: 'El método dice qué quiere hacer quien pide.' },
  { text: 'Lleva un código `200`', answer: 'res', why: 'El código de estado cuenta cómo ha ido, y eso solo lo sabe quien contesta.' },
  { text: 'La envía el navegador', answer: 'req', why: 'El navegador es quien pide.' },
  { text: 'Trae el HTML que se va a dibujar', answer: 'res', why: 'El HTML es el contenido que devuelve el servidor.' },
  { text: 'Dice qué ruta se quiere', answer: 'req', why: 'La ruta es lo que se pide.' },
]
const sides = [
  { id: 'req', label: 'Petición', icon: Send },
  { id: 'res', label: 'Respuesta', icon: MailOpen },
]

const appRoutes = [
  { path: '/', page: 'Portada' },
  { path: '/saludo', page: 'Hola' },
  { path: '/hora', page: 'Son las 10:15' },
]
const tries = [
  {
    url: 'localhost:8080/saludo', path: '/saludo', answer: '200',
    why: {
      200: 'Hay un programa en el `8080` y tiene código para `/saludo`.',
      404: 'Mira la lista de rutas de la aplicación.',
      none: 'Fíjate en el puerto de la dirección y en el puerto donde espera la aplicación.',
    },
  },
  {
    url: 'localhost:8080/adios', path: '/adios', answer: '404',
    why: {
      200: 'Para dar una página, la aplicación necesita código para esa ruta. Mira la lista.',
      404: 'La petición llega, pero no hay código para `/adios`.',
      none: 'El puerto es el de la aplicación, así que alguien recibe la petición.',
    },
  },
  {
    url: 'localhost:8080', path: '/', answer: '200',
    why: {
      200: 'Sin ruta escrita, se pide `/`, y la aplicación la atiende.',
      404: 'Piensa qué ruta se pide cuando no escribes ninguna.',
      none: 'El puerto está en la dirección, y es el de la aplicación.',
    },
  },
  {
    url: 'localhost:9000/saludo', path: '/saludo', answer: 'none',
    why: {
      200: 'La ruta existe en tu aplicación, pero mira a qué puerto va la petición.',
      404: 'Un `404` lo envía un programa que ha recibido la petición. ¿Quién espera en ese puerto?',
      none: 'En el `9000` no hay nadie esperando: no llega ninguna respuesta.',
    },
  },
]

const write = `Dirección:
[[scheme]]://[[host]]:[[port]]/[[path]]

Petición:
[[method]] /productos HTTP/1.1`
const writeGaps = {
  scheme: { accept: ['http'], why: 'Las reglas de los mensajes. Aquí sin protegerlos.', width: 6 },
  host: { accept: ['localhost'], why: 'Hay un nombre que significa «este mismo ordenador».', width: 11 },
  port: { accept: ['9000'], why: 'El número que elige el programa. Vuelve a leer el enunciado.', width: 6 },
  path: { accept: ['productos'], why: 'Lo que se pide. La barra ya está puesta.', width: 11 },
  method: { accept: ['GET'], why: 'El método que significa «dame esto». Se escribe en mayúsculas.', width: 6 },
}

const situations = [
  {
    ask: 'Paras tu aplicación y recargas `http://localhost:8080/`. ¿Qué ves?',
    options: [
      { text: 'Un `404`', ok: false, why: 'El `404` lo envía un programa en marcha, y acabas de pararlo.' },
      { text: 'Que no se puede conectar', ok: true, why: 'Ya no hay nadie esperando en ese puerto, así que no llega respuesta.' },
      { text: 'La página de antes, con un `200`', ok: false, why: 'Un `200` es una respuesta, y ya no hay quien responda.' },
    ],
  },
  {
    ask: 'La respuesta trae `<h1>Adiós</h1>`. ¿Qué ves en la ventana?',
    options: [
      { text: 'El texto `<h1>Adiós</h1>`, tal cual', ok: false, why: 'El navegador no enseña las etiquetas: las lee para saber cómo dibujar.' },
      { text: '«Adiós» como título', ok: true, why: '`<h1>` marca un título, y el navegador lo dibuja como tal.' },
      { text: 'Un `404`, porque dice adiós', ok: false, why: 'El código de estado va aparte del contenido: no depende de lo que diga el texto.' },
    ],
  },
  {
    ask: 'Pides `/hora` dos veces, con un minuto entre una y otra. ¿Qué pasa?',
    options: [
      { text: 'Las dos respuestas son iguales, porque la ruta es la misma', ok: false, why: 'La ruta elige el código, y ese código se ejecuta de nuevo cada vez.' },
      { text: 'La segunda da `404`, porque la ruta ya se usó', ok: false, why: 'Una ruta se puede pedir todas las veces que haga falta.' },
      { text: 'Cada respuesta dice la hora de ese momento', ok: true, why: 'El código se ejecuta en cada petición.' },
    ],
  },
]
</script>

<template>
  <RBlock id="intro" title="Práctica" layout="center">
    <div class="text-center">
      <span class="rt-tile rt-blue rt-ink mx-auto"><Globe class="!size-16" aria-hidden="true" /></span>
      <h1>Práctica</h1>
      <p>Seis ejercicios. Cada uno abre el siguiente.</p>
    </div>
  </RBlock>

  <RBlock id="url" title="Desmonta la dirección" layout="ex" gate="e1" :total="4" heading="Desmonta la dirección" kind="Toca la parte que responde" :icon="Link2" color="violet">
    <UrlPartsExercise :rounds="urls" />
  </RBlock>

  <RBlock id="journey" title="El viaje de una petición" layout="ex" gate="e2" :total="1" heading="El viaje de una petición" kind="Ordena los pasos" :icon="List" color="pink">
    <OrderExercise :steps="journey" explanation="Dirección, petición, ruta, código, respuesta y dibujo." />
  </RBlock>

  <RBlock id="sides" title="¿Petición o respuesta?" layout="ex" gate="e3" :total="5" heading="¿Petición o respuesta?" kind="De cuál de los dos mensajes se habla" :icon="FileCode2" color="blue">
    <SortExercise :items="messages" :choices="sides" />
  </RBlock>

  <RBlock id="try" title="Prueba la aplicación" layout="ex" gate="e4" :total="4" heading="Prueba la aplicación" kind="Predice y compruébalo" :icon="AppWindow" color="green">
    <TryAppExercise :routes="appRoutes" :rounds="tries" />
  </RBlock>

  <RBlock id="write" title="Escríbela tú" layout="ex" gate="e5" :total="5" heading="Escríbela tú" kind="Tu aplicación espera en el puerto 9000 de tu ordenador. Pide su ruta de productos." :icon="Keyboard" color="amber">
    <GapsExercise :code="write" :gaps="writeGaps" lang="http" />
  </RBlock>

  <RBlock id="situations" title="¿Qué pasa si…?" layout="ex" gate="e6" :total="3" heading="¿Qué pasa si…?" kind="Tres casos" :icon="Server" color="cyan">
    <PredictExercise :rounds="situations" />
  </RBlock>

  <RBlock id="done" title="Práctica completada" layout="center">
    <div class="text-center">
      <span class="rt-tile rt-green rt-ink mx-auto"><Flag aria-hidden="true" /></span>
      <h2>Práctica completada</h2>
      <p>Ya sabes quién pide, quién responde y qué dice cada parte de una dirección.</p>
    </div>
    <RNext />
  </RBlock>
</template>
