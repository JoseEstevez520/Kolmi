<script setup>
import { Eye, Files, Flag, Layout, Link2, ListOrdered, Play, Repeat, Replace, Route, Search, Send, Stethoscope, Table2, Type, Users } from '@lucide/vue'
import RBlock from '../../../components/routes/RBlock.vue'
import RNext from '../../../components/routes/RNext.vue'
import RelateExercise from '../../../components/routes/RelateExercise.vue'
import SortExercise from '../../../components/routes/SortExercise.vue'
import OrderExercise from '../../../components/routes/OrderExercise.vue'
import PredictExercise from '../../../components/routes/PredictExercise.vue'
import { ThymeleafLogo } from '../../../components/routes/logos.js'
import PagePickExercise from './PagePickExercise.vue'
import TemplateLab from './TemplateLab.vue'
import { AVISO, LISTA, OFERTA, OFERTA_MODEL, PRECIO, SIN_AVISO, TITULO } from './templates.js'

// «Thymeleaf y el Model», practice: the marks, who does what, which page comes out of a Model,
// changing the Model until the page is what is asked, what happens when something is off, and the
// way of a request to its page.
const pairs = [
  { id: 'text', term: '`th:text`', icon: Type, color: 'amber', desc: 'Pone un dato dentro de la etiqueta', why: 'Sustituye lo que hay dentro de la etiqueta, no la etiqueta entera.' },
  { id: 'if', term: '`th:if`', icon: Eye, color: 'blue', desc: 'Deja la etiqueta solo si el dato es verdadero', why: 'Decide si la etiqueta sale o desaparece.' },
  { id: 'each', term: '`th:each`', icon: Repeat, color: 'green', desc: 'Repite la etiqueta por cada elemento de una lista', why: 'Trabaja con una lista, y saca una etiqueta por elemento.' },
  { id: 'href', term: '`th:href`', icon: Link2, color: 'violet', desc: 'Escribe un enlace a una ruta de la aplicación', why: 'Va con `@{…}`, y la ruta entre las llaves.' },
  { id: 'replace', term: '`th:replace`', icon: Replace, color: 'pink', desc: 'Cambia la etiqueta por un fragmento guardado aparte', why: 'El fragmento es el trozo con nombre, que está en otro fichero.' },
]

const who = [
  { text: 'Mete `producto` en el Model', answer: 'controller', why: 'Es el método del controlador el que rellena el Model.' },
  { text: 'Dice dónde va cada dato, con `${producto}`', answer: 'template', why: 'Los huecos están escritos en la plantilla.' },
  { text: 'Cambia `${producto}` por «Teclado»', answer: 'thymeleaf', why: 'Rellenar los huecos es su trabajo.' },
  { text: 'Devuelve el nombre de la vista, `oferta`', answer: 'controller', why: 'Lo devuelve el método.' },
  { text: 'Es un fichero de la carpeta `templates/`', answer: 'template', why: 'Una plantilla es una vista con huecos, y las vistas están ahí.' },
  { text: 'Entrega al navegador una página sin marcas `th:`', answer: 'thymeleaf', why: 'Las marcas las lee él y las quita al rellenar.' },
]
const sides = [
  { id: 'controller', label: 'El controlador', icon: Route, color: 'violet' },
  { id: 'template', label: 'La plantilla', icon: Layout, color: 'pink' },
  { id: 'thymeleaf', label: 'Thymeleaf', icon: ThymeleafLogo },
]

const base = { producto: 'Ratón', precio: 25, enOferta: false, parecidos: ['Teclado'] }
const picks = [
  {
    ask: 'Este es el Model. ¿Qué página sale?',
    nodes: [TITULO, PRECIO, AVISO, LISTA],
    model: base,
    right: 1,
    why: 'Con `enOferta` en `false`, el aviso desaparece. El resto se rellena con su dato, y la lista tiene un solo elemento.',
    wrong: [
      { model: { ...base, enOferta: true }, why: 'Ahí `enOferta` valdría `true`. En este Model es `false`, así que el aviso desaparece.' },
      { model: { ...base, parecidos: [] }, why: 'La lista tiene un elemento, `Teclado`: sale un `<li>`.' },
    ],
  },
  {
    ask: 'Ahora el método se ha olvidado de `enOferta`. ¿Qué página sale?',
    nodes: [TITULO, PRECIO, AVISO, LISTA],
    model: { producto: 'Teclado', precio: 49, parecidos: ['Ratón', 'Pantalla'] },
    right: 2,
    why: 'Un dato que no está en el Model cuenta como falso para `th:if`: el aviso desaparece, y sin ningún error.',
    wrong: [
      { model: { producto: 'Teclado', precio: 49, enOferta: true, parecidos: ['Ratón', 'Pantalla'] }, why: 'Para que saliera el aviso, `enOferta` tendría que estar en el Model y ser `true`.' },
      { model: { producto: 'Teclado', precio: 49, parecidos: ['Ratón'] }, why: 'Aquí la lista tiene dos elementos, no uno.' },
    ],
  },
  {
    ask: 'Esta plantilla tiene `th:if` y `th:unless` sobre el mismo dato. ¿Qué página sale?',
    nodes: [TITULO, PRECIO, AVISO, SIN_AVISO],
    model: { producto: 'Pantalla', precio: 120, enOferta: false },
    right: 0,
    why: '`enOferta` es `false`: `th:if` quita el aviso y `th:unless` deja el «Precio normal».',
    wrong: [
      { model: { producto: 'Pantalla', precio: 120, enOferta: true }, why: 'Con `true` pasaría al revés: sale el aviso y no «Precio normal».' },
      { model: { precio: 120, enOferta: false }, why: '`producto` sí está en el Model, así que el título lleva su dato.' },
    ],
  },
  {
    ask: 'El método guarda el producto con `"Producto"`, con mayúscula, y la plantilla lee `${producto}`. ¿Qué página sale?',
    nodes: [TITULO, PRECIO, LISTA],
    model: { Producto: 'Teclado', precio: 49, parecidos: ['Ratón', 'Pantalla', 'Auriculares'] },
    right: 1,
    why: 'Las mayúsculas cuentan: `producto` no está en el Model, y el `<h1>` se queda vacío, sin error. Los otros datos están bien escritos y se rellenan.',
    wrong: [
      { model: { producto: 'Teclado', precio: 49, parecidos: ['Ratón', 'Pantalla', 'Auriculares'] }, why: 'Eso pasaría si el nombre fuera `producto`, tal como lo busca la plantilla.' },
      { model: { Producto: 'Teclado', precio: 49, parecidos: ['Ratón', 'Pantalla'] }, why: 'La lista tiene tres elementos, no dos.' },
    ],
  },
]

const goals = [
  { text: 'El título dice «Ratón» y el precio, `25`.', met: (p) => p[0]?.text === 'Ratón' && p[1]?.text === '25' },
  { text: 'No sale el aviso «¡En oferta!».', met: (p) => !p.some((e) => e.text === '¡En oferta!') },
  { text: 'Salen tres productos parecidos.', met: (p) => p.find((e) => e.tag === 'ul')?.children.length === 3 },
  { text: 'La lista queda vacía: ningún `<li>`.', met: (p) => p.find((e) => e.tag === 'ul')?.children.length === 0 },
  { text: 'El título queda vacío, y la página sigue sin error.', met: (p) => p[0]?.tag === 'h1' && p[0].text === '' },
]

const methodCode = (extra = '') => `@RestController
public class Tienda {

    @GetMapping("/oferta")
    String oferta(Model model) {
        model.addAttribute("producto", "Teclado");${extra}
        return "oferta";
    }
}`
const off = [
  {
    ask: 'Un `@RestController` mete el dato en el Model y devuelve `"oferta"`. Existe `templates/oferta.html`. ¿Qué recibe el navegador?',
    code: methodCode(),
    options: [
      { text: 'El texto `oferta`', ok: true, why: 'Con `@RestController`, lo que devuelve el método es el contenido de la respuesta. Thymeleaf ni se entera.' },
      { text: 'La página `oferta.html`, con «Teclado»', ok: false, why: 'Eso pasaría con `@Controller`, donde lo que se devuelve es el nombre de una vista.' },
      { text: 'Un `500`', ok: false, why: 'No hay ningún fallo: el texto se envía tal cual.' },
    ],
  },
  {
    ask: 'Ahora con `@Controller`, pero el método devuelve `"ofertas"`, con una `s`, y el fichero se llama `oferta.html`. ¿Qué responde?',
    code: methodCode().replace('@RestController', '@Controller').replace('return "oferta"', 'return "ofertas"'),
    options: [
      { text: 'Un `500`', ok: true, why: 'No hay ninguna página llamada `ofertas`, así que no hay nada que enviar.' },
      { text: 'La página `oferta.html`', ok: false, why: 'Spring busca el nombre exacto. `ofertas` no es `oferta`.' },
      { text: 'Un `404`', ok: false, why: 'La ruta sí se atiende. Lo que falta es la página.' },
    ],
  },
  {
    ask: 'Pides `GET /oferta` dos veces. El método llena el Model las dos veces. ¿Qué trae el Model al empezar la segunda?',
    options: [
      { text: 'Nada: es uno nuevo, y el método lo rellena otra vez', ok: true, why: 'El Model vive solo durante una petición.' },
      { text: 'Lo que dejó la primera petición', ok: false, why: 'Eso lo hace un bean, que es uno solo y recuerda. El Model no.' },
      { text: 'Solo el dato que se metió primero', ok: false, why: 'No arrastra nada de la petición anterior.' },
    ],
  },
]

const steps = [
  { text: 'Llega `GET /oferta` y Spring busca la ruta en su mapa', color: 'blue', icon: Search, why: 'Sin ruta que coincida no habría método que llamar.' },
  { text: 'Spring llama al método y le pasa un Model vacío', color: 'violet', icon: Play, why: 'El método lo pide como parámetro.' },
  { text: 'El método mete los datos con `addAttribute`', color: 'cyan', icon: Table2, why: 'Primero se rellena el Model.' },
  { text: 'El método devuelve el nombre de la vista, `oferta`', color: 'pink', icon: Layout, why: 'Solo entonces dice qué plantilla usar.' },
  { text: 'Thymeleaf rellena `oferta.html` con el Model', color: 'green', icon: ThymeleafLogo, why: 'Necesita las dos cosas: la plantilla y los datos.' },
  { text: 'La respuesta lleva la página al navegador', color: 'amber', icon: Send, why: 'Lo último: la página ya rellena.' },
]

const parts = [
  {
    ask: 'Tres plantillas piden la cabecera con `<div th:replace="~{fragmentos :: cabecera}"></div>`. Cambias el enlace de la cabecera en `fragmentos.html`. ¿En cuántas páginas cambia?',
    options: [
      { text: 'En las tres', ok: true, why: 'Todas piden el mismo fragmento, y se rellena cada vez que se sirve la página.' },
      { text: 'Solo en `fragmentos.html`', ok: false, why: 'Las otras lo piden con `th:replace`: si cambia el fragmento, cambian con él.' },
      { text: 'En ninguna, hasta copiarlo a mano en cada una', ok: false, why: 'Copiar a mano es justo lo que el fragmento evita.' },
    ],
  },
  {
    ask: 'La plantilla tiene `<a th:href="@{/contacto}">Contacto</a>`. La aplicación se publica sin ningún principio común. ¿Qué enlace recibe el navegador?',
    mono: true,
    options: [
      { text: '<a href="/contacto">Contacto</a>', ok: true, why: 'Thymeleaf escribe el enlace con la ruta y quita la marca.' },
      { text: '<a th:href="@{/contacto}">Contacto</a>', ok: false, why: 'Las marcas `th:` las lee Thymeleaf y no llegan al navegador.' },
      { text: '<a>Contacto</a>', ok: false, why: '`th:href` pone el enlace: sin él el texto no llevaría a ninguna parte.' },
    ],
  },
]
</script>

<template>
  <RBlock id="intro" title="Práctica" layout="center">
    <div class="text-center">
      <span class="rt-tile mx-auto"><ThymeleafLogo class="!size-16" /></span>
      <h1>Práctica</h1>
      <p>Siete ejercicios. Cada uno abre el siguiente.</p>
    </div>
  </RBlock>

  <RBlock id="relate" title="Relaciona" layout="ex" gate="e1" :total="5" heading="Relaciona" kind="Cada marca con lo que hace" :icon="Link2" color="violet">
    <RelateExercise :pairs="pairs" />
  </RBlock>

  <RBlock id="who" title="¿Quién lo hace?" layout="ex" gate="e2" :total="6" heading="¿Quién lo hace?" kind="El controlador, la plantilla o Thymeleaf" :icon="Users" color="green">
    <SortExercise :items="who" :choices="sides" />
  </RBlock>

  <RBlock id="pick" title="¿Qué página sale?" layout="wide" gate="e3" :total="4" heading="¿Qué página sale?" kind="Una plantilla, un Model y tres páginas posibles" :icon="Layout" color="pink">
    <PagePickExercise :rounds="picks" />
  </RBlock>

  <RBlock id="lab" title="Cambia el Model" layout="wide" gate="e4" :total="5" heading="Cambia el Model" kind="Consigue cada cosa en la página, cambiando los datos" :icon="Table2" color="cyan">
    <TemplateLab :nodes="OFERTA" :model="OFERTA_MODEL" :goals="goals" />
  </RBlock>

  <RBlock id="off" title="¿Qué pasa?" layout="ex" gate="e5" :total="3" heading="¿Qué pasa?" kind="Tres casos" :icon="Stethoscope" color="blue">
    <PredictExercise :rounds="off" />
  </RBlock>

  <RBlock id="order" title="De la petición a la página" layout="ex" gate="e6" :total="1" heading="De la petición a la página" kind="Ordena lo que pasa" :icon="ListOrdered" color="amber">
    <OrderExercise :steps="steps" explanation="Spring encuentra la ruta, llama al método con un Model vacío, el método lo rellena y devuelve la vista, Thymeleaf la rellena y la respuesta la lleva al navegador." />
  </RBlock>

  <RBlock id="parts" title="Enlaces y fragmentos" layout="ex" gate="e7" :total="2" heading="Enlaces y fragmentos" kind="Dos casos" :icon="Files" color="green">
    <PredictExercise :rounds="parts" />
  </RBlock>

  <RBlock id="done" title="Práctica completada" layout="center">
    <div class="text-center">
      <span class="rt-tile rt-green rt-ink mx-auto"><Flag aria-hidden="true" /></span>
      <h2>Práctica completada</h2>
      <p>Ya sabes cómo una página se rellena con los datos del Model.</p>
    </div>
    <RNext />
  </RBlock>
</template>
