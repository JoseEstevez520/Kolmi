<script setup>
import { markRaw } from 'vue'
import { Box, Clock, Flag, Keyboard, Link2, List, PackageCheck, Play, Search, SearchCode, Stethoscope, Tag, Workflow } from '@lucide/vue'
import RBlock from '../../../components/routes/RBlock.vue'
import RNext from '../../../components/routes/RNext.vue'
import RelateExercise from '../../../components/routes/RelateExercise.vue'
import SortExercise from '../../../components/routes/SortExercise.vue'
import OrderExercise from '../../../components/routes/OrderExercise.vue'
import PredictExercise from '../../../components/routes/PredictExercise.vue'
import { SpringBootLogo, SpringLogo } from '../../../components/routes/logos.js'
import ContextCard from './ContextCard.vue'
import ContainerLabExercise from './ContainerLabExercise.vue'

const pairs = [
  { id: 'container', term: 'Contenedor', icon: Box, color: 'green', desc: 'Donde Spring guarda los objetos que crea', why: 'Es un almacén, no un objeto concreto.' },
  { id: 'bean', term: 'Bean', icon: PackageCheck, color: 'cyan', desc: 'Un objeto que crea y guarda Spring', why: 'Es lo que hay dentro del almacén.' },
  { id: 'di', term: 'Inyección de dependencias', icon: Link2, color: 'blue', desc: 'Spring pasa a un bean lo que pide en su constructor', why: 'Fíjate en quién da y quién recibe.' },
  { id: 'ioc', term: 'Inversión de control', icon: SpringLogo, color: 'violet', desc: 'El control de crear los objetos pasa de tu código a Spring', why: 'Es la idea general, no una marca ni una pieza.' },
  { id: 'qual', term: '`@Qualifier`', icon: Tag, color: 'amber', desc: 'Elige un bean entre varios, por su nombre', why: 'Esta marca sirve para elegir.' },
]

const who = [
  { text: 'Escribir el constructor que pide un `Mensajero`', answer: 'you', why: 'Qué necesita cada clase lo dices tú.' },
  { text: 'Marcar `Correo` con `@Component`', answer: 'you', why: 'La marca la escribes tú; Spring la lee.' },
  { text: 'Crear el objeto `Correo`', answer: 'spring', why: 'Ya no escribes `new`: lo crea Spring.' },
  { text: 'Pasar el `Correo` al constructor de `Avisador`', answer: 'spring', why: 'Eso es la inyección.' },
  { text: 'Crear el `Correo` antes que el `Avisador`', answer: 'spring', why: 'Spring ordena las creaciones según lo que pide cada uno.' },
  { text: 'Decir cuál de dos `Mensajero` se usa, con `@Primary`', answer: 'you', why: 'Spring no elige por ti: si hay dos, lo dices tú.' },
]
const sides = [
  { id: 'you', label: 'Lo haces tú', icon: Keyboard },
  { id: 'spring', label: 'Lo hace Spring', icon: SpringBootLogo },
]

const steps = [
  { text: 'Spring arranca y recorre el paquete de la clase principal', color: 'green', icon: Play, why: 'Antes de crear nada tiene que saber qué clases hay.' },
  { text: 'Encuentra las clases marcadas, `Correo` y `Avisador`', color: 'amber', icon: SearchCode, why: 'Solo las marcadas pasan a ser beans.' },
  { text: 'Ve que el constructor de `Avisador` pide un `Mensajero`', color: 'violet', icon: Search, why: 'Lo descubre al ir a crear el `Avisador`.' },
  { text: 'Crea primero `correo`, que es un `Mensajero`', color: 'cyan', icon: Box, why: 'El `Avisador` no se puede crear sin su `Mensajero`.' },
  { text: 'Crea `avisador` y le pasa `correo`', color: 'blue', icon: Link2, why: 'Para pasárselo, el `correo` tiene que existir.' },
]

const card = markRaw(ContextCard)
const ok = [{ text: 'Started TiendaApplication in 1.3 seconds', kind: 'ok' }]
const missing = [
  { text: 'APPLICATION FAILED TO START', kind: 'err' },
  { text: "Parameter 0 of constructor in com.ejemplo.tienda.Avisador required a bean of type 'com.ejemplo.tienda.Mensajero' that could not be found." },
]
const several = [
  { text: 'APPLICATION FAILED TO START', kind: 'err' },
  { text: 'Parameter 0 of constructor in com.ejemplo.tienda.Avisador required a single bean, but 2 were found:' },
  { text: '  - correo' },
  { text: '  - sms' },
]
const start = (ask, classes, output, answer, why) => ({
  ask,
  figure: card,
  figureProps: { classes },
  output,
  options: [
    { text: 'Arranca', ok: answer === 'ok', why: answer === 'ok' ? why : 'Mira qué pide cada constructor y qué beans hay.' },
    { text: 'No arranca: falta un bean', ok: answer === 'missing', why: answer === 'missing' ? why : answer === 'ok' ? 'Hay un bean que sirve para lo que se pide.' : 'Hay más de uno que sirve.' },
    { text: 'No arranca: sobran beans', ok: answer === 'several', why: answer === 'several' ? why : answer === 'ok' ? 'No hay dos candidatos para lo mismo.' : 'Falta uno, no sobran.' },
  ],
})
const Correo = (marks = ['@Component']) => ({ name: 'Correo', marks })
const Sms = (marks = ['@Component']) => ({ name: 'Sms', marks })
const Avisador = (marks = ['@Service'], asks = 'Mensajero') => ({ name: 'Avisador', marks, asks })
const starts = [
  start('`Correo` implementa `Mensajero`, y `Avisador` lo pide. ¿Arranca?', [Correo(), Avisador()], ok, 'ok', '`Avisador` pide un `Mensajero` y hay exactamente uno.'),
  start('¿Y si a `Correo` se le olvida la marca?', [Correo([]), Avisador()], missing, 'missing', 'Ningún bean es un `Mensajero`.'),
  start('¿Y con dos `Mensajero` marcados?', [Correo(), Sms(), Avisador()], several, 'several', 'Hay dos candidatos y nada dice cuál.'),
  start('Lo mismo, pero con `@Primary` en `Sms`.', [Correo(), Sms(['@Component', '@Primary']), Avisador()], ok, 'ok', '`@Primary` dice cuál vale por defecto: `Sms`.'),
  start('Lo mismo, pero `Avisador` pide el `correo` por su nombre.', [Correo(), Sms(), Avisador(['@Service'], '@Qualifier("correo") Mensajero')], ok, 'ok', '`@Qualifier("correo")` elige uno entre los dos.'),
  start('`Avisador` ha perdido su marca. Nadie lo pide.', [Correo(), Avisador([])], ok, 'ok', 'Una clase sin marca no es un bean: Spring ni la mira, y no hay nada que fallar.'),
]

const names = [
  {
    ask: '¿Cómo se llama el bean de la clase `Correo`?',
    options: [
      { text: '`correo`', ok: true, why: 'El nombre de la clase con la primera letra en minúscula.' },
      { text: '`Correo`', ok: false, why: 'El nombre del bean empieza en minúscula.' },
      { text: '`bean1`', ok: false, why: 'Spring no numera: usa el nombre de la clase.' },
    ],
  },
  {
    ask: '¿Y el de `InformeVentas`?',
    options: [
      { text: '`informeventas`', ok: false, why: 'Solo cambia la primera letra.' },
      { text: '`informeVentas`', ok: true, why: 'La primera letra en minúscula y lo demás igual.' },
      { text: '`InformeVentas`', ok: false, why: 'La primera letra pasa a minúscula.' },
    ],
  },
  {
    ask: 'Quieres elegir `InformeVentas` con `@Qualifier`. ¿Qué escribes?',
    options: [
      { text: '`@Qualifier("informeVentas")`', ok: true, why: 'Se pide por el nombre del bean.' },
      { text: '`@Qualifier("InformeVentas")`', ok: false, why: 'Ese es el nombre de la clase, no el del bean.' },
      { text: '`@Qualifier(InformeVentas)`', ok: false, why: 'El nombre va entre comillas.' },
    ],
  },
]

const need = (label, type, gets, because, waits) => ({ label, type, gets, because, waits })
const spring = [
  {
    ask: 'Hazte Spring. Estas clases están en el paquete de la clase principal y el contenedor está vacío. Crea los beans, uno a uno, en un orden que funcione.',
    why: 'Primero lo que no pide nada, luego lo que pide lo que ya existe, y a cada uno se le pasa lo que su constructor pide. `Informe` no lleva marca: nunca llegó a ser un bean.',
    classes: [
      { name: 'Almacen', marks: ['@Component'], needs: [] },
      { name: 'Correo', marks: ['@Component'], impl: 'Mensajero', needs: [] },
      { name: 'Avisador', marks: ['@Service'], needs: [need('Mensajero mensajero', 'Mensajero', 'correo', 'el único `Mensajero` que hay es `correo`.', '`avisador` pide un `Mensajero`: el único es `correo`, que todavía no está en el contenedor.')] },
      {
        name: 'Tienda',
        marks: ['@Service'],
        needs: [
          need('Avisador avisador', 'Avisador', 'avisador', 'el parámetro es un `Avisador`, y solo `avisador` lo es.', '`tienda` pide un `Avisador`, y todavía no está en el contenedor.'),
          need('Almacen almacen', 'Almacen', 'almacen', 'el parámetro es un `Almacen`, y solo `almacen` lo es.', '`tienda` pide un `Almacen`, y todavía no está en el contenedor.'),
        ],
      },
      { name: 'Informe', marks: [], needs: [need('Tienda tienda', 'Tienda', 'tienda', 'solo `tienda` es una `Tienda`.', '`informe` pide una `Tienda`.')] },
    ],
  },
  {
    ask: 'Otra vez. Ahora hay dos `Mensajero`, y hay que leer bien qué recibe cada uno.',
    why: '`avisador` recibe `sms` porque lleva `@Primary`; `informe` pide `correo` por su nombre con `@Qualifier`. Y `Resumen` sin marca se queda fuera.',
    classes: [
      { name: 'Correo', marks: ['@Component'], impl: 'Mensajero', needs: [] },
      { name: 'Sms', marks: ['@Component', '@Primary'], impl: 'Mensajero', needs: [] },
      { name: 'Avisador', marks: ['@Service'], needs: [need('Mensajero mensajero', 'Mensajero', 'sms', 'hay dos `Mensajero`, y `sms` lleva `@Primary`: es el que vale si nadie dice otra cosa.', '`avisador` pide un `Mensajero`: con dos, `@Primary` hace que reciba `sms`, y `sms` todavía no está en el contenedor.')] },
      {
        name: 'Informe',
        marks: ['@Service'],
        needs: [
          need('Avisador avisador', 'Avisador', 'avisador', 'el parámetro es un `Avisador`, y solo `avisador` lo es.', '`informe` pide un `Avisador`, y todavía no está en el contenedor.'),
          need('@Qualifier("correo") Mensajero mensajero', 'Mensajero', 'correo', '`@Qualifier("correo")` elige ese bean por su nombre, aunque `sms` sea el `@Primary`.', '`informe` pide el `correo` por su nombre, y todavía no está en el contenedor.'),
        ],
      },
      { name: 'Resumen', marks: [], needs: [need('Informe informe', 'Informe', 'informe', 'solo `informe` es un `Informe`.', '`resumen` pide un `Informe`.')] },
    ],
  },
]

const decideCode = `@Service
public class Informe { … }

public class Resumen { … }

@Component
public class Aviso { … }`
const decisions = [
  {
    ask: 'Hay dos `Mensajero`, `correo` y `sms`. Quieres usar `sms` casi siempre, y solo un sitio necesita `correo`. ¿Qué haces?',
    options: [
      { text: '`@Primary` en `Sms`, y `@Qualifier("correo")` donde se pide `correo`', ok: true, why: '`@Primary` es el que vale si no se dice otra cosa, y `@Qualifier` elige por nombre en el sitio que necesita el otro.' },
      { text: '`@Primary` en los dos', ok: false, why: 'Si los dos valen por defecto, Spring vuelve a no saber cuál elegir.' },
      { text: 'Nada: Spring elige el primero que encuentra', ok: false, why: 'Spring no adivina: con dos candidatos no arranca.' },
    ],
  },
  {
    ask: 'Spring arranca con estas clases en el paquete de la clase principal. ¿Cuál **no** será un bean?',
    code: decideCode,
    options: [
      { text: '`Informe`', ok: false, why: '`@Service` la marca, así que es un bean.' },
      { text: '`Resumen`', ok: true, why: 'No lleva marca: Spring ni la mira.' },
      { text: '`Aviso`', ok: false, why: '`@Component` la marca, así que es un bean.' },
    ],
  },
  {
    ask: 'En código ajeno ves `@Autowired` sobre un atributo. ¿Por qué se recomienda más pedirlo por el constructor?',
    options: [
      { text: 'Porque así se ve lo que la clase necesita y el atributo puede ser `final`', ok: true, why: 'Sobre un atributo se esconde lo que la clase necesita, y no deja el atributo `final`.' },
      { text: 'Porque con `@Autowired` Spring no inyecta nada', ok: false, why: 'Sí inyecta: las tres formas dan lo mismo.' },
      { text: 'Porque el constructor evita tener que marcar la clase', ok: false, why: 'La clase se marca igual para que sea un bean.' },
    ],
  },
]

const broken = [
  {
    ask: 'Marcas `Avisador` con `@Service`, pero a `Correo`, que es el único `Mensajero`, se le ha olvidado la marca. ¿Qué pasa?',
    options: [
      { text: 'La aplicación no arranca: nadie es un `Mensajero`', ok: true, why: 'Sin marca, `Correo` no es un bean, y `Avisador` no encuentra lo que pide.' },
      { text: 'Arranca, y `Avisador` crea su `Correo` por su cuenta', ok: false, why: 'Spring no crea nada que no esté marcado, ni lo inventa.' },
      { text: 'Arranca, pero `Avisador` recibe `null`', ok: false, why: 'Spring prefiere no arrancar a dar un `null`.' },
    ],
  },
  {
    ask: '`Avisador` y `Otro` piden un `Mensajero`, y hay un solo `Correo`. ¿Reciben el mismo objeto?',
    options: [
      { text: 'Sí: Spring crea un solo objeto de `Correo` y lo reparte', ok: true, why: 'Un bean es un objeto, y todos los que lo piden reciben ese.' },
      { text: 'No: cada uno recibe un `Correo` nuevo', ok: false, why: 'Spring no crea uno por cada petición: crea uno solo.' },
      { text: 'Depende de cuál se cree antes', ok: false, why: 'El orden no cambia que el objeto sea el mismo.' },
    ],
  },
  {
    ask: '`Correo` es un bean, pero dentro de `Avisador` escribes `new Correo()`. ¿Qué pasa?',
    options: [
      { text: 'Funciona, pero ese `Correo` no es el bean: lo has creado tú, y vuelves a quedar atado', ok: true, why: '`new` crea otro objeto, ajeno a Spring. Se pierde justo lo que Spring ofrece.' },
      { text: 'No compila: un bean no se puede crear con `new`', ok: false, why: 'Compila. Es solo que ese objeto no es el que guarda Spring.' },
      { text: 'Spring lo detecta y le pone el bean en su lugar', ok: false, why: 'Spring solo interviene en lo que crea él.' },
    ],
  },
]
</script>

<template>
  <RBlock id="intro" title="Práctica" layout="center">
    <div class="text-center">
      <SpringLogo class="mx-auto mb-5 !size-16" />
      <h1>Práctica</h1>
      <p>Siete ejercicios. Cada uno abre el siguiente.</p>
    </div>
  </RBlock>

  <RBlock id="relate" title="Relaciona" layout="ex" gate="e1" :total="5" heading="Relaciona" kind="Cada palabra con lo que es" :icon="Link2" color="violet">
    <RelateExercise :pairs="pairs" />
  </RBlock>

  <RBlock id="who" title="¿Quién lo hace?" layout="ex" gate="e2" :total="6" heading="¿Quién lo hace?" kind="Tú o Spring" :icon="Search" color="green">
    <SortExercise :items="who" :choices="sides" />
  </RBlock>

  <RBlock id="order" title="Del arranque a la inyección" layout="ex" gate="e3" :total="1" heading="Del arranque a la inyección" kind="Ordena lo que hace Spring" :icon="List" color="pink">
    <OrderExercise :steps="steps" explanation="Recorre el paquete, encuentra las clases marcadas, ve lo que pide `Avisador`, crea antes `correo` y después `avisador`, al que le pasa `correo`." />
  </RBlock>

  <RBlock id="starts" title="¿Arranca?" layout="ex" gate="e4" :total="6" heading="¿Arranca?" kind="Mira las clases y las marcas" :icon="Clock" color="cyan">
    <PredictExercise :rounds="starts" />
  </RBlock>

  <RBlock id="names" title="El nombre del bean" layout="ex" gate="e5" :total="3" heading="El nombre del bean" kind="Tres casos" :icon="Tag" color="amber">
    <PredictExercise :rounds="names" />
  </RBlock>

  <RBlock id="be-spring" title="Hazte Spring" layout="ex" gate="e6" :total="2" heading="Hazte Spring" kind="Crea los beans y pasa a cada uno lo que pide" :icon="Workflow" color="blue">
    <ContainerLabExercise :rounds="spring" />
  </RBlock>

  <RBlock id="decide" title="Decide tú" layout="ex" gate="e7" :total="3" heading="Decide tú" kind="Tres casos" :icon="Tag" color="violet">
    <PredictExercise :rounds="decisions" />
  </RBlock>

  <RBlock id="broken" title="Algo no va" layout="ex" gate="e8" :total="3" heading="Algo no va" kind="Encuentra qué pasa" :icon="Stethoscope" color="green">
    <PredictExercise :rounds="broken" />
  </RBlock>

  <RBlock id="done" title="Práctica completada" layout="center">
    <div class="text-center">
      <span class="rt-tile rt-green rt-ink mx-auto"><Flag aria-hidden="true" /></span>
      <h2>Práctica completada</h2>
      <p>Ya sabes quién crea los objetos y cómo le llega a cada uno lo que necesita.</p>
    </div>
    <RNext />
  </RBlock>
</template>
