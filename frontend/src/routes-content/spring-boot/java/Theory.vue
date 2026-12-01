<script setup>
import { BookOpen, CircleHelp, Cpu, Languages, Library } from '@lucide/vue'
import RBlock from '../../../components/routes/RBlock.vue'
import RNext from '../../../components/routes/RNext.vue'
import RScene from '../../../components/routes/RScene.vue'
import RTerminal from '../../../components/routes/RTerminal.vue'
import RText from '../../../components/routes/RText.vue'
import QuizExercise from '../../../components/routes/QuizExercise.vue'
import { JavaLogo } from '../../../components/routes/logos.js'
import ProgramFigure from './ProgramFigure.vue'
import TranslateFigure from './TranslateFigure.vue'
import PipelineFigure from './PipelineFigure.vue'
import FirstProgramFigure from './FirstProgramFigure.vue'

// «¿Qué es Java?»: what a program is, why Java translates in two steps, and a first program.
const program = [
  'Un **programa** es una lista de **instrucciones|amber**. El ordenador las cumple una a una, de arriba abajo.',
  'Quien las cumple es el **procesador|blue**. Y solo entiende sus propias instrucciones, que son números.',
  'Escribir así sería insufrible. Por eso se usa un **lenguaje de programación**: texto con palabras y reglas fijas que una persona puede leer. **Java|amber** es uno.',
  'Pero el procesador sigue sin entender ese texto. Alguien tiene que **traducirlo**.',
]
const translate = [
  'Una forma es traducir tu texto a los números de un ordenador concreto. Eso es **compilar**, y lo hace un programa: el **compilador|violet**.',
  'El problema: esa traducción solo sirve ahí. Con otro **sistema operativo** (el programa base del ordenador: Windows, Linux, macOS) hay que hacer otra.',
  'Java hace otra cosa. Compila una sola vez a un lenguaje intermedio que el procesador no entiende por sí solo: el **bytecode|pink**.',
  'Y cada ordenador tiene un programa que sí lo entiende y lo ejecuta allí: la **máquina virtual de Java**, o **JVM|cyan**. Hay una para cada sistema.',
  'Resultado: escribes y compilas **una vez**, y el mismo bytecode funciona en cualquier ordenador que tenga su JVM. Para eso existe Java así.',
]
const pipeline = [
  'Tu texto se guarda en un fichero terminado en `.java`. Es el **código fuente|amber**.',
  'En la **terminal** (la ventana donde se escriben órdenes) lo compilas con `javac Hola.java`. `javac` es el compilador de Java.',
  'Si el texto está bien, aparece `Hola.class`: dentro va el **bytecode|pink**.',
  'Con `java Hola` arrancas la **JVM|cyan** y le pides que ejecute ese bytecode.',
  'El programa hace lo suyo. Este escribe `Hola` en la pantalla.',
]
const first = [
  'Esto es un programa entero. Vamos línea a línea; hoy no hace falta entender todas las palabras.',
  'En Java el código va dentro de una **clase**, aquí `Hola`, y el fichero se llama igual: `Hola.java`. Qué es una clase por dentro tiene su propio tema.',
  '`main` es el **punto de entrada**: la JVM empieza a ejecutar por aquí. Esa línea se escribe siempre así. Java distingue mayúsculas: `Main` no es `main`.',
  '`System.out.println` escribe una línea en la pantalla: entre los paréntesis va el texto, **entre comillas**, y sale tal cual. El `;` cierra la instrucción.',
  'Las instrucciones se ejecutan **en orden**: primero la de arriba y después la siguiente.',
  'Las **llaves** `{ }` marcan dónde empieza y dónde acaba cada parte. Cada una que se abre, se cierra.',
]
const errorLines = [
  { text: 'javac Hola.java', kind: 'cmd' },
  { text: "Hola.java:3: error: ';' expected", kind: 'err' },
  { text: '        System.out.println("Hola")', kind: 'out' },
  { text: '                                  ^', kind: 'out' },
  { text: '1 error', kind: 'err' },
]
const kit = [
  { icon: Languages, color: 'violet', name: '`javac`', what: 'el compilador' },
  { icon: Cpu, color: 'cyan', name: 'La JVM', what: 'se arranca con `java`' },
  { icon: Library, color: 'amber', name: 'La biblioteca', what: 'código ya escrito, como `println`' },
]
const options = [
  { text: 'Porque el procesador solo entiende sus propias instrucciones, que son números, y no el texto de un lenguaje', ok: true, why: 'Por eso hace falta traducir el texto antes de que el procesador pueda cumplirlo.' },
  { text: 'Porque el texto de Java es demasiado largo para él', ok: false, why: 'El tamaño no es el problema: el procesador cumple tantas instrucciones como haga falta. Lo que no entiende es el idioma.' },
  { text: 'Porque el procesador solo puede cumplir una instrucción', ok: false, why: 'Cumple una tras otra, de arriba abajo, todas las que haya.' },
  { text: 'Porque Java no se puede usar con ningún sistema operativo', ok: false, why: 'Java se usa en Windows, Linux y macOS. Lo que falla es que el procesador no lee texto.' },
]
const recap = [
  'Java es un **lenguaje de programación|amber**: un texto con reglas que escribes tú.',
  '`javac` lo compila a **bytecode|pink**, en un fichero `.class`.',
  'La **JVM|cyan** de cada ordenador ejecuta ese bytecode. Por eso el mismo programa vale para todos.',
]
</script>

<template>
  <RBlock id="intro" title="¿Qué es Java?" layout="center">
    <div class="text-center">
      <JavaLogo class="mx-auto mb-6 !size-24" />
      <h1>¿Qué es Java?</h1>
      <p>El lenguaje en el que vas a escribir todo el curso. Antes de usarlo, qué problema resuelve.</p>
    </div>
  </RBlock>

  <RScene id="program" title="Un programa" :says="program" v-slot="{ step }">
    <ProgramFigure :step="step" />
  </RScene>

  <RScene id="translate" title="Por qué Java traduce dos veces" :says="translate" v-slot="{ step }">
    <TranslateFigure :step="step" />
  </RScene>

  <RScene id="pipeline" title="De tu fichero a la pantalla" :says="pipeline" v-slot="{ step }">
    <PipelineFigure :step="step" />
  </RScene>

  <RScene id="first" title="Tu primer programa" :says="first" v-slot="{ step }">
    <FirstProgramFigure :step="step" />
  </RScene>

  <RBlock id="errors" title="Si escribes algo mal" layout="figure">
    <h2 class="text-center">Si escribes algo mal</h2>
    <p class="text-center">El compilador revisa tu texto antes de nada. Si algo no cumple las reglas, te dice el fichero y la <span class="rt-w rt-red">línea</span>, y <strong>no crea</strong> el <code class="rt-code">.class</code>. Es un <strong>error de compilación</strong>.</p>
    <RTerminal :lines="errorLines" :rows="5" class="mx-auto mt-5 max-w-xl" />
    <p class="mt-4 text-center !text-base"><RText text="Aquí dice que en la línea 3 esperaba un `;`." /></p>
  </RBlock>

  <RBlock id="jdk" title="Lo que instalas: el JDK" layout="figure">
    <h2 class="text-center">Lo que instalas: el JDK</h2>
    <p class="text-center">Para programar en Java instalas el <span class="rt-w rt-amber">JDK</span> (<em>Java Development Kit</em>). Viene por versiones numeradas, como Java 25.</p>
    <div class="rt-window mx-auto mt-5 max-w-2xl p-4">
      <div class="mb-3 flex items-center gap-2 font-semibold"><JavaLogo class="size-7" />JDK</div>
      <div class="grid gap-3 sm:grid-cols-3">
        <div v-for="(k, i) in kit" :key="k.name" class="rt-part rt-appear flex flex-col items-center gap-1.5 px-3 py-4 text-center" :class="`rt-${k.color}`" :style="{ animationDelay: `${i * 0.18}s` }">
          <component :is="k.icon" class="size-7 rt-ink" aria-hidden="true" />
          <span class="font-semibold"><RText :text="k.name" /></span>
          <span class="text-label text-fg-secondary"><RText :text="k.what" /></span>
        </div>
      </div>
    </div>
    <p class="mt-4 text-center !text-base">Una <strong>biblioteca</strong> es código que alguien ya escribió y que tu programa puede usar.</p>
  </RBlock>

  <RBlock id="check" title="Comprueba la idea" layout="ex" gate="q1" :total="1" heading="Comprueba la idea" kind="Una sola respuesta es la buena" :icon="CircleHelp" color="blue">
    <QuizExercise question="Escribes un programa en Java y se lo das tal cual al procesador. ¿Por qué no lo entiende?" :options="options" />
  </RBlock>

  <RBlock id="recap" title="Lo que te llevas" layout="center">
    <span class="rt-tile"><BookOpen class="rt-amber rt-ink !size-11" aria-hidden="true" /></span>
    <h2>Lo que te llevas</h2>
    <ul class="grid gap-3">
      <li v-for="r in recap" :key="r" class="text-lg leading-relaxed text-fg-secondary"><RText :text="r" /></li>
    </ul>
    <RNext />
  </RBlock>
</template>
