<script setup>
import { BookOpen, Box, CircleHelp, Search } from '@lucide/vue'
import RBlock from '../../../components/routes/RBlock.vue'
import RNext from '../../../components/routes/RNext.vue'
import RScene from '../../../components/routes/RScene.vue'
import RText from '../../../components/routes/RText.vue'
import QuizExercise from '../../../components/routes/QuizExercise.vue'
import PredictExercise from '../../../components/routes/PredictExercise.vue'
import { SpringLogo } from '../../../components/routes/logos.js'
import WiringFigure from './WiringFigure.vue'
import ContainerFigure from './ContainerFigure.vue'
import InjectionFigure from './InjectionFigure.vue'
import FailFigure from './FailFigure.vue'
import FormsFigure from './FormsFigure.vue'

// «Inyección de dependencias y beans»: who creates the objects, the container and the beans, how
// a bean receives what it needs, what goes wrong and the other ways of asking.
const wiring = [
  'En la lección de Java creaste los objetos tú, con `new`, y se los pasaste a quien los pedía.',
  'Con más clases, alguien tiene que saber **quién necesita a quién**, y crear cada objeto **antes** que los que lo piden.',
  'Y cambiar una pieza, usar un `Sms` en vez de un `Correo`, obliga a tocar cada sitio donde se creó.',
  'Spring hace ese trabajo. Se llama **inversión de control|green**: el control de crear los objetos pasa de tu código a Spring.',
]
const container = [
  'Al arrancar, Spring monta un almacén para los objetos: el **contenedor|green**.',
  'Lo que Spring crea y guarda ahí son **beans|cyan**: objetos de tus clases.',
  '¿De qué clases? De las que **marcas**. `@Component` dice «crea un objeto de esta clase». La que no lleva marca se queda fuera.',
  'Cada bean tiene un **nombre**: el de la clase con la primera letra en minúscula.',
  'Y Spring crea **un solo objeto** de cada clase. Todos los que lo piden reciben ese mismo.',
]
const injection = [
  '`Avisador` pide un `Mensajero` en su constructor. No crea nada: solo pide.',
  'Cuando Spring va a crear el `Avisador`, mira lo que pide su constructor: un `Mensajero`.',
  'Busca en el contenedor un bean de ese tipo. `correo` lo es, porque `Correo` implementa `Mensajero`.',
  'Y **se lo pasa** al constructor. Eso es la **inyección de dependencias|blue**: Spring da a cada bean lo que necesita.',
  'Para dárselo, el `correo` tiene que existir ya. Por eso Spring crea **primero** lo que los demás piden.',
]
const fail = [
  'Si ningún bean sirve (aquí, a `Correo` le falta la marca), la aplicación **no arranca**, y lo dice con claridad.',
  'Si sirven **dos**, tampoco: Spring no sabe cuál darle. Te dice cuáles hay.',
  'Se elige con `@Primary` en uno: es el que vale cuando no se dice otra cosa.',
  'O con `@Qualifier` en lo que pide, diciendo el **nombre del bean**. Aquí, `correo`.',
]
const forms = [
  'Lo que has visto, el constructor, es la forma recomendada. Con un solo constructor no hace falta `@Autowired`.',
  'En código ajeno verás `@Autowired` sobre un atributo. Funciona, pero esconde lo que la clase necesita y no deja el atributo `final`.',
  'Y a veces sobre un método set, para lo que puede faltar. Las tres inyectan lo mismo.',
]
const roles = [
  { mark: '@Component', who: 'Una clase cualquiera', color: 'amber' },
  { mark: '@Service', who: 'La lógica de la aplicación', color: 'green' },
  { mark: '@Repository', who: 'El acceso a los datos', color: 'cyan' },
  { mark: '@RestController', who: 'Las peticiones web', color: 'violet' },
]
const midCode = `@Component
public class Correo implements Mensajero { … }

@Service
public class Avisador {
    public Avisador(Mensajero mensajero) { … }
}`
const mid = [
  {
    ask: 'Spring arranca con estas dos clases. ¿Qué recibe el constructor de `Avisador`?',
    code: midCode,
    options: [
      { text: 'El bean `correo`', ok: true, why: 'Es el único bean que es un `Mensajero`.' },
      { text: 'Un `Mensajero` nuevo, que crea Spring solo para él', ok: false, why: 'Una interfaz no se puede crear. Y Spring reparte los beans que ya tiene.' },
      { text: 'Nada: tendrías que escribir `new Correo()` tú', ok: false, why: 'Justo de eso se encarga Spring.' },
    ],
  },
  {
    ask: '¿Qué se crea antes?',
    code: midCode,
    options: [
      { text: '`Avisador`, porque es el que se pide', ok: false, why: 'Para crear el `Avisador` hace falta ya un `Mensajero`.' },
      { text: '`Correo`: el `Avisador` lo necesita', ok: true, why: 'Spring crea primero lo que los demás piden.' },
      { text: 'Da igual: se crean a la vez', ok: false, why: 'No da igual: uno necesita al otro.' },
    ],
  },
]
const options = [
  { text: 'No arranca: hay dos beans que son `Mensajero` y Spring no sabe cuál elegir', ok: true, why: 'Con dos candidatos y sin `@Primary` ni `@Qualifier`, Spring no decide por ti.' },
  { text: 'Arranca y usa el primero que encuentra', ok: false, why: 'Spring no adivina: prefiere no arrancar a darte el bean equivocado.' },
  { text: 'Arranca y usa los dos a la vez', ok: false, why: 'El constructor pide **un** `Mensajero`, no una lista.' },
  { text: 'Arranca, pero `Avisador` recibe `null`', ok: false, why: 'Si no encuentra uno o encuentra varios, no sigue adelante.' },
]
const recap = [
  'Con Spring, **tú no creas los objetos**: es la **inversión de control|green**.',
  'El **contenedor|green** guarda los **beans|cyan**: uno por cada clase marcada, con el nombre de la clase en minúscula.',
  'Un bean que **pide algo en su constructor** lo recibe de Spring: **inyección de dependencias|blue**. Crea antes lo que hace falta.',
  'Si falta o sobra un bean, no arranca. Con `@Primary` o `@Qualifier` eliges.',
]
</script>

<template>
  <RBlock id="intro" title="Inyección de dependencias y beans" layout="center">
    <div class="text-center">
      <SpringLogo class="mx-auto mb-6 !size-24" />
      <h1>Inyección de dependencias y beans</h1>
      <p>Quién crea los objetos de tu aplicación, y cómo te llegan.</p>
    </div>
  </RBlock>

  <RScene id="wiring" title="Crear los objetos a mano" :says="wiring" v-slot="{ step }">
    <WiringFigure :step="step" />
  </RScene>

  <RScene id="container" title="El contenedor y los beans" :says="container" v-slot="{ step }">
    <ContainerFigure :step="step" />
  </RScene>

  <RBlock id="roles" title="Una marca por papel" layout="figure">
    <h2 class="text-center">Una marca por papel</h2>
    <p class="text-center">Hay más marcas que <code class="rt-code">@Component</code> para crear un bean. Para Spring las cuatro hacen lo mismo: <strong>la clase pasa a ser un bean</strong>. Cambia el papel que cuentan.</p>
    <div class="mt-5 grid gap-3 sm:grid-cols-2">
      <div v-for="(r, i) in roles" :key="r.mark" class="rt-part rt-appear flex items-center gap-3 px-4 py-3" :class="`rt-${r.color}`" :style="{ animationDelay: `${i * 0.12}s` }">
        <Box class="size-6 flex-none rt-ink" aria-hidden="true" />
        <span class="font-mono font-semibold">{{ r.mark }}</span>
        <span class="ml-auto text-right text-label text-fg-secondary">{{ r.who }}</span>
      </div>
    </div>
  </RBlock>

  <RScene id="injection" title="La inyección" :says="injection" v-slot="{ step }">
    <InjectionFigure :step="step" />
  </RScene>

  <RBlock id="mid" title="Haz de Spring" layout="ex" gate="q1" :total="2" heading="Haz de Spring" kind="Qué recibe cada bean" :icon="Search" color="green">
    <PredictExercise :rounds="mid" />
  </RBlock>

  <RScene id="fail" title="Cuando algo falla" :says="fail" v-slot="{ step }">
    <FailFigure :step="step" />
  </RScene>

  <RScene id="forms" title="Otras formas de pedirlo" :says="forms" v-slot="{ step }">
    <FormsFigure :step="step" />
  </RScene>

  <RBlock id="check" title="Comprueba la idea" layout="ex" gate="q2" :total="1" heading="Comprueba la idea" kind="Una sola respuesta es la buena" :icon="CircleHelp" color="blue">
    <QuizExercise question="`Avisador` pide un `Mensajero`. Hay un `Correo` y un `Sms`, los dos con `@Component`, y nada más. ¿Qué pasa al arrancar?" :options="options" />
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
