<script setup>
import { markRaw } from 'vue'
import { Blocks, FileCode2, Flag, Keyboard, Languages, Laptop, Link2, List, Monitor, Package, Cpu, SquareTerminal } from '@lucide/vue'
import RBlock from '../../../components/routes/RBlock.vue'
import RNext from '../../../components/routes/RNext.vue'
import RelateExercise from '../../../components/routes/RelateExercise.vue'
import OrderExercise from '../../../components/routes/OrderExercise.vue'
import PredictExercise from '../../../components/routes/PredictExercise.vue'
import GapsExercise from '../../../components/routes/GapsExercise.vue'
import BlocksExercise from '../../../components/routes/BlocksExercise.vue'
import { JavaLogo } from '../../../components/routes/logos.js'
import ComputerCard from './ComputerCard.vue'

const pairs = [
  { id: 'source', term: 'Código fuente', icon: FileCode2, color: 'amber', desc: 'El texto que escribes, en un fichero `.java`', why: 'El código fuente es lo que escribes tú, antes de traducir nada.' },
  { id: 'javac', term: '`javac`', icon: Languages, color: 'violet', desc: 'El programa que traduce tu texto antes de ejecutarlo', why: '`javac` traduce. No ejecuta tu programa ni es un fichero.' },
  { id: 'bytecode', term: 'Bytecode', icon: Package, color: 'pink', desc: 'El lenguaje intermedio que va dentro del `.class`', why: 'El bytecode no hace nada por sí solo: es el resultado de compilar.' },
  { id: 'jvm', term: 'JVM', icon: Cpu, color: 'cyan', desc: 'El programa de cada ordenador que ejecuta el `.class`', why: 'La JVM trabaja al ejecutar, cuando el `.class` ya existe.' },
  { id: 'jdk', term: 'JDK', icon: JavaLogo, color: 'amber', desc: 'Lo que instalas para programar, con todo dentro', why: 'El JDK no es una sola pieza: es todo lo que se instala junto.' },
]

const steps = [
  { text: 'Escribes el programa en `Hola.java`', color: 'amber', icon: FileCode2, why: 'Sin código fuente no hay nada que traducir.' },
  { text: 'Escribes en la terminal `javac Hola.java`', color: 'violet', icon: SquareTerminal, why: 'El compilador necesita el fichero ya escrito, y tiene que pasar antes de ejecutar nada.' },
  { text: 'Aparece `Hola.class`, con el bytecode', color: 'pink', icon: Package, why: 'El `.class` es lo que sale de compilar.' },
  { text: 'Escribes `java Hola` y arranca la JVM', color: 'cyan', icon: Cpu, why: 'La JVM necesita que el `.class` ya exista.' },
  { text: 'La JVM ejecuta el bytecode y sale `Hola`', color: 'green', icon: Monitor, why: 'El resultado solo aparece al ejecutar.' },
]

const program = (name, ...lines) => `public class ${name} {
    public static void main(String[] args) {
${lines.map((l) => `        ${l}`).join('\n')}
    }
}`

const outputs = [
  {
    ask: '¿Qué escribe este programa?',
    file: 'Orden.java',
    code: program('Orden', 'System.out.println("Dos");', 'System.out.println("Uno");', 'System.out.println("Tres");'),
    grid: 'sm:grid-cols-3',
    mono: true,
    options: [
      { text: 'Uno\nDos\nTres', ok: false, why: 'La JVM no ordena por lo que dice el texto: cumple las instrucciones de arriba abajo.' },
      { text: 'Dos\nUno\nTres', ok: true, why: 'Salen en el orden en que están escritas.' },
      { text: 'Tres\nUno\nDos', ok: false, why: 'Eso sería de abajo arriba, y las instrucciones se ejecutan de arriba abajo.' },
    ],
  },
  {
    ask: '¿Y este?',
    file: 'Texto.java',
    code: program('Texto', 'System.out.println("Hola");', 'System.out.println("javac Hola.java");'),
    grid: 'sm:grid-cols-3',
    mono: true,
    options: [
      { text: 'Hola\njavac Hola.java', ok: true, why: 'Lo que va entre comillas se escribe tal cual, aunque parezca una orden.' },
      { text: 'Hola', ok: false, why: 'Hay dos instrucciones que escriben, así que salen dos líneas.' },
      { text: 'Hola\n(y compila Hola.java)', ok: false, why: 'Entre comillas es solo texto: no se cumple como una orden.' },
    ],
  },
  {
    ask: 'Compilas y ejecutas este. Mira bien: ¿qué pasa?',
    file: 'Dos.java',
    code: program('Dos', 'System.out.println("Primero");', 'System.out.println("Segundo")'),
    output: [
      { text: 'javac Dos.java', kind: 'cmd' },
      { text: "Dos.java:4: error: ';' expected", kind: 'err' },
    ],
    options: [
      { text: 'Escribe `Primero` y después da un error', ok: false, why: 'El fallo se descubre al compilar, antes de ejecutar ninguna instrucción.' },
      { text: 'No se ejecuta nada: no llega a crearse el `.class`', ok: true, why: 'Falta un `;`. Es un error de compilación, así que no hay bytecode que ejecutar.' },
      { text: 'Escribe `Primero` y `Segundo`', ok: false, why: 'Hay una instrucción que no está cerrada, y el compilador no la completa por ti.' },
    ],
  },
]

const card = markRaw(ComputerCard)
const machines = [
  {
    ask: '¿Funciona?',
    figure: card,
    figureProps: { os: 'macOS', has: [{ text: 'JVM', kind: 'tool' }, { text: 'Hola.class', kind: 'file' }], command: 'java Hola' },
    options: [
      { text: 'Sí: sale `Hola`', ok: true, why: 'Tiene el bytecode y una JVM que lo ejecuta. Da igual dónde se compiló.' },
      { text: 'No: el `.class` se compiló en otro ordenador', ok: false, why: 'El bytecode no depende del ordenador donde se compiló.' },
      { text: 'No: le falta `Hola.java`', ok: false, why: 'Para ejecutar basta el `.class`. El código fuente hace falta para compilar.' },
    ],
  },
  {
    ask: '¿Y en este?',
    figure: card,
    figureProps: { os: 'Linux', has: [{ text: 'JVM', kind: 'none' }, { text: 'Hola.class', kind: 'file' }], command: 'java Hola' },
    options: [
      { text: 'Sí: el `.class` ya está compilado', ok: false, why: 'Está compilado a bytecode, y el procesador no lo entiende por sí solo.' },
      { text: 'Sí: Linux entiende el bytecode', ok: false, why: 'El sistema operativo no lo ejecuta solo. Para eso está la JVM de cada sistema.' },
      { text: 'No: no hay quien ejecute el bytecode', ok: true, why: 'Sin JVM, el bytecode no se puede ejecutar.' },
    ],
  },
  {
    ask: 'Último. Fíjate en lo que tiene y en la orden.',
    figure: card,
    figureProps: { os: 'Windows', has: [{ text: 'JDK', kind: 'tool' }, { text: 'Hola.java', kind: 'file' }], command: 'java Hola' },
    options: [
      { text: 'Sí: el JDK trae la JVM', ok: false, why: 'La trae, pero con `java Hola` le pides ejecutar bytecode, y aquí solo hay código fuente.' },
      { text: 'No: antes hay que compilar con `javac Hola.java`', ok: true, why: '`java Hola` busca el bytecode, y todavía no existe `Hola.class`.' },
      { text: 'No: en Windows hay que escribir otro programa', ok: false, why: 'El código fuente es el mismo para todos los sistemas.' },
    ],
  },
]

const completion = `public class [[cls]] {
    public static void [[main]](String[] args) {
        System.out.[[print]]("Buenos días")[[end]]
    }
}`
const completionGaps = {
  cls: { accept: ['Saludo'], why: 'La clase se llama igual que su fichero. Mira el nombre de arriba.' },
  main: { accept: ['main'], why: 'Es el punto de entrada, por donde empieza la JVM. Cuidado con las mayúsculas.' },
  print: { accept: ['println'], why: 'Es lo que escribe una línea en la pantalla. Cuidado con las mayúsculas.', width: 9 },
  end: { accept: [';'], why: '¿Con qué se cierra una instrucción?', width: 3 },
}

const blocks = [
  {
    ask: 'Monta la instrucción que escribe `Adiós` en la pantalla.',
    answer: ['System', '.', 'out', '.', 'println', '(', '"Adiós"', ')', ';'],
    extra: ['Println', 'Adiós'],
    traps: { Println: 'Java distingue mayúsculas de minúsculas.', 'Adiós': 'El texto que se escribe va entre comillas.' },
    why: 'Mira el primer programa: empieza por `System` y los puntos separan las partes. El texto va entre paréntesis y al final se cierra la instrucción.',
  },
  {
    ask: 'Ahora la orden de la terminal que **compila** `Saludo.java`.',
    answer: ['javac', 'Saludo.java'],
    extra: ['java', 'Saludo.class'],
    traps: { java: '`java` ejecuta. Para traducir se usa otro programa.', 'Saludo.class': 'El `.class` es lo que sale de compilar, no lo que se compila.' },
    why: 'Primero el programa que traduce y después el fichero que traduce.',
  },
  {
    ask: 'Y la que **ejecuta** el resultado.',
    answer: ['java', 'Saludo'],
    extra: ['javac', 'Saludo.class'],
    traps: { javac: '`javac` traduce, no ejecuta.', 'Saludo.class': 'Al ejecutar se escribe solo el nombre de la clase, sin `.class` detrás.' },
    why: 'Primero el programa que arranca la JVM y después qué tiene que ejecutar.',
  },
]
</script>

<template>
  <RBlock id="intro" title="Práctica" layout="center">
    <div class="text-center">
      <JavaLogo class="mx-auto mb-5 !size-16" />
      <h1>Práctica</h1>
      <p>Seis ejercicios. Cada uno abre el siguiente.</p>
    </div>
  </RBlock>

  <RBlock id="relate" title="Relaciona" layout="ex" gate="e1" :total="5" heading="Relaciona" kind="Cada palabra con lo que es" :icon="Link2" color="violet">
    <RelateExercise :pairs="pairs" />
  </RBlock>

  <RBlock id="order" title="Del fichero a la pantalla" layout="ex" gate="e2" :total="1" heading="Del fichero a la pantalla" kind="Ordena los pasos" :icon="List" color="pink">
    <OrderExercise :steps="steps" explanation="Escribir, compilar, tener el `.class`, arrancar la JVM y ejecutar." />
  </RBlock>

  <RBlock id="output" title="¿Qué sale por pantalla?" layout="ex" gate="e3" :total="3" heading="¿Qué sale por pantalla?" kind="Haz de ordenador" :icon="Monitor" color="green">
    <PredictExercise :rounds="outputs" />
  </RBlock>

  <RBlock id="machines" title="¿En este ordenador funciona?" layout="ex" gate="e4" :total="3" heading="¿En este ordenador funciona?" kind="Mira qué tiene y qué se escribe" :icon="Laptop" color="blue">
    <PredictExercise :rounds="machines" />
  </RBlock>

  <RBlock id="write" title="Escribe lo que falta" layout="ex" gate="e5" :total="4" heading="Escribe lo que falta" kind="El programa tiene que escribir «Buenos días»" :icon="Keyboard" color="amber">
    <GapsExercise :code="completion" :gaps="completionGaps" title="Saludo.java" />
  </RBlock>

  <RBlock id="blocks" title="Móntalo con piezas" layout="ex" gate="e6" :total="3" heading="Móntalo con piezas" kind="Sobran algunas" :icon="Blocks" color="cyan">
    <BlocksExercise :rounds="blocks" />
  </RBlock>

  <RBlock id="done" title="Práctica completada" layout="center">
    <div class="text-center">
      <span class="rt-tile rt-green rt-ink mx-auto"><Flag aria-hidden="true" /></span>
      <h2>Práctica completada</h2>
      <p>Ya sabes qué es Java y qué pasa entre tu texto y la pantalla.</p>
    </div>
    <RNext />
  </RBlock>
</template>
