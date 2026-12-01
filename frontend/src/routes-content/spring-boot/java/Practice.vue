<script setup>
import { CircleHelp, Coffee, FileCode2, Flag, Hand, Languages, Link2, List, ListOrdered, Monitor, Cpu, SquareTerminal, Sun, Wrench, UserRound } from '@lucide/vue'
import RBlock from '../../../components/routes/RBlock.vue'
import RNext from '../../../components/routes/RNext.vue'
import RelateExercise from '../../../components/routes/RelateExercise.vue'
import OrderExercise from '../../../components/routes/OrderExercise.vue'
import PredictExercise from '../../../components/routes/PredictExercise.vue'
import { JavaLogo } from '../../../components/routes/logos.js'
import CompileLabExercise from './CompileLabExercise.vue'

const pairs = [
  { id: 'program', term: 'Programa', icon: ListOrdered, color: 'amber', desc: 'Una lista de instrucciones que el ordenador cumple una a una', why: 'Un programa es la lista. Quien la cumple es otra cosa.' },
  { id: 'cpu', term: 'Procesador', icon: Cpu, color: 'blue', desc: 'Quien cumple las instrucciones, y solo entiende las suyas: números', why: 'El procesador cumple instrucciones; no las escribe.' },
  { id: 'language', term: 'Lenguaje de programación', icon: Languages, color: 'violet', desc: 'Texto con palabras y reglas fijas que una persona puede leer', why: 'Es lo que se escribe para no tener que usar números.' },
  { id: 'source', term: 'Código fuente', icon: FileCode2, color: 'pink', desc: 'El texto que escribes, en un fichero `.java`', why: 'El código fuente es lo que escribes tú.' },
  { id: 'jdk', term: 'JDK', icon: JavaLogo, color: 'cyan', desc: 'Lo que instalas para programar, con todo dentro', why: 'El JDK no es una sola pieza: es todo lo que se instala junto.' },
]

const steps = [
  { text: '`System.out.println("Buenos días");`', color: 'amber', icon: Sun, why: 'Es lo primero que tiene que salir.' },
  { text: '`System.out.println("Me llamo Ana");`', color: 'pink', icon: UserRound, why: 'Va después del saludo, y antes de lo demás.' },
  { text: '`System.out.println("¿Quieres un café?");`', color: 'cyan', icon: Coffee, why: 'Sale después de que Ana se presente.' },
  { text: '`System.out.println("Hasta luego");`', color: 'green', icon: Hand, why: 'Es lo último que tiene que salir.' },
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
      { text: 'Uno\nDos\nTres', ok: false, why: 'El programa no ordena por lo que dice el texto: cumple las instrucciones de arriba abajo.' },
      { text: 'Dos\nUno\nTres', ok: true, why: 'Salen en el orden en que están escritas.' },
      { text: 'Tres\nUno\nDos', ok: false, why: 'Eso sería de abajo arriba, y las instrucciones se cumplen de arriba abajo.' },
    ],
  },
  {
    ask: '¿Y este?',
    file: 'Cuenta.java',
    code: program('Cuenta', 'System.out.println("2 + 2");', 'System.out.println("Fin");'),
    grid: 'sm:grid-cols-3',
    mono: true,
    options: [
      { text: '2 + 2\nFin', ok: true, why: 'Lo que va entre comillas se escribe tal cual, aunque parezca una cuenta.' },
      { text: '4\nFin', ok: false, why: 'Entre comillas no se calcula nada: sale el texto.' },
      { text: 'Fin', ok: false, why: 'Hay dos instrucciones que escriben, así que salen dos líneas.' },
    ],
  },
  {
    ask: 'Una más. Cuenta bien las líneas.',
    file: 'Eco.java',
    code: program('Eco', 'System.out.println("Hola");', 'System.out.println("Adiós");', 'System.out.println("Hola");'),
    grid: 'sm:grid-cols-3',
    mono: true,
    options: [
      { text: 'Hola\nAdiós', ok: false, why: 'Cada instrucción se cumple cuando le toca, aunque repita el texto de otra: son tres.' },
      { text: 'Hola\nHola\nAdiós', ok: false, why: 'No se agrupan: salen en el orden en que están escritas.' },
      { text: 'Hola\nAdiós\nHola', ok: true, why: 'Tres instrucciones, de arriba abajo.' },
    ],
  },
]

const faults = [
  {
    ask: 'Compilas este programa y sale `Dos.java:4: error: \';\' expected`. ¿Qué arreglas?',
    file: 'Dos.java',
    code: program('Dos', 'System.out.println("Primero");', 'System.out.println("Segundo")'),
    options: [
      { text: 'Cierro con `;` la instrucción de la línea 4', ok: true, why: 'El error dice el fichero, la línea y lo que espera: un `;`. La instrucción de `"Segundo"` no está cerrada.' },
      { text: 'Pongo comillas en `Primero`', ok: false, why: 'Ya las tiene, y el error habla de la línea 4.' },
      { text: 'Cambio el nombre del fichero', ok: false, why: 'El fichero y la clase se llaman igual: `Dos`.' },
    ],
  },
  {
    ask: 'El compilador protesta de esta línea. ¿Qué le falta?',
    file: 'Saludo.java',
    code: program('Saludo', 'System.out.println(Hola);'),
    options: [
      { text: 'Un `;` al final', ok: false, why: 'Ya lo tiene.' },
      { text: 'Comillas alrededor de `Hola`', ok: true, why: 'El texto que se escribe va entre comillas.' },
      { text: 'Otra instrucción antes', ok: false, why: 'Una sola vale. Lo que falla está entre los paréntesis.' },
    ],
  },
  {
    ask: 'Este programa no compila. ¿Por qué?',
    file: 'Fin.java',
    code: `public class Fin {
    public static void main(String[] args) {
        System.out.println("Fin");
}`,
    options: [
      { text: 'Falta cerrar una llave', ok: true, why: 'Cada llave que se abre se cierra, y aquí se abren dos y solo se cierra una.' },
      { text: 'Falta el `;` de `println`', ok: false, why: 'Lo tiene, justo después de los paréntesis.' },
      { text: 'La instrucción tendría que ir fuera de `main`', ok: false, why: '`main` es donde empieza el programa: las instrucciones van dentro.' },
    ],
  },
]

const decisions = [
  {
    ask: 'Guardas el programa en `Hola.java`, pero dentro pones `public class Adios`. ¿Qué pasa con esa regla?',
    options: [
      { text: 'No se cumple: el fichero se llama igual que la clase, así que hay que cambiar uno de los dos', ok: true, why: 'Para la clase `Hola` el fichero es `Hola.java`. Aquí no coinciden.' },
      { text: 'Da igual: el nombre del fichero es libre', ok: false, why: 'El fichero se llama igual que la clase que lleva dentro.' },
      { text: 'Java cambia el nombre de la clase por ti', ok: false, why: 'Java no cambia tu código: lo lee tal cual lo escribes.' },
    ],
  },
  {
    ask: 'Escribes `Main` con mayúscula en lugar de `main`. ¿Qué pasa?',
    options: [
      { text: 'Es lo mismo: las mayúsculas no cuentan', ok: false, why: 'Java distingue mayúsculas: `Main` no es `main`.' },
      { text: 'Ya no es el punto de entrada, porque `Main` no es `main`', ok: true, why: 'El punto de entrada se llama `main`, escrito justo así.' },
      { text: 'El programa empieza por otra línea cualquiera', ok: false, why: 'Empieza por `main`. Si no lo encuentra, no tiene por dónde empezar.' },
    ],
  },
  {
    ask: 'Quieres empezar a programar en Java en tu ordenador. ¿Qué instalas?',
    options: [
      { text: 'Solo un programa para escribir texto', ok: false, why: 'Con eso escribes el código, pero te falta todo lo demás que trae el JDK.' },
      { text: 'Una biblioteca', ok: false, why: 'Una biblioteca es código ya escrito que usa tu programa. No basta para programar.' },
      { text: 'El JDK, que trae todo lo necesario', ok: true, why: 'El JDK es el kit completo para programar en Java.' },
    ],
  },
]

const lab = [
  {
    ask: 'Tienes `Hola.java` y nada más. Consigue que salga `Hola` por la pantalla.',
    name: 'Hola',
    lines: [
      { text: 'public class Hola {' },
      { text: '    public static void main(String[] args) {' },
      { text: '        System.out.println("Hola");' },
      { text: '    }' },
      { text: '}' },
    ],
    goal: ['Hola'],
    why: '`java` ejecuta lo que hay en el `.class`, y el `.class` lo crea `javac`. Primero se compila y después se ejecuta.',
  },
  {
    ask: 'Este programa tiene un fallo. Léelo en lo que dice el compilador, arréglalo y consigue que salga todo.',
    name: 'Saludo',
    lines: [
      { text: 'public class Saludo {' },
      { text: '    public static void main(String[] args) {' },
      { text: '        System.out.println("Buenos días");' },
      { text: '        System.out.println("Hasta luego")', bad: '        System.out.println("Hasta luego");' },
      { text: '    }' },
      { text: '}' },
    ],
    goal: ['Buenos días', 'Hasta luego'],
    why: 'El error dice el fichero y la línea, y no se crea ningún `.class` hasta que el texto esté bien.',
  },
  {
    ask: 'Ya lo has compilado y ejecutado una vez. Ahora quieres que salga también `Adiós`.',
    name: 'Eco',
    compiled: true,
    lines: [
      { text: 'public class Eco {' },
      { text: '    public static void main(String[] args) {' },
      { text: '        System.out.println("Hola");' },
      { text: '    }' },
      { text: '}' },
    ],
    add: { label: 'Añadir la línea que escribe Adiós', line: '        System.out.println("Adiós");' },
    goal: ['Hola', 'Adiós'],
    why: 'El `.class` se creó con el texto de antes. Cambiar el `.java` no lo cambia: hay que volver a compilar.',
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

  <RBlock id="order" title="Instrucciones en orden" layout="ex" gate="e2" :total="1" heading="Instrucciones en orden" kind="Ordena las líneas para que salga: Buenos días, Me llamo Ana, ¿Quieres un café?, Hasta luego" :icon="List" color="pink">
    <OrderExercise :steps="steps" explanation="El programa cumple las instrucciones de arriba abajo, así que salen en el orden en que las escribes." />
  </RBlock>

  <RBlock id="output" title="¿Qué sale por pantalla?" layout="ex" gate="e3" :total="3" heading="¿Qué sale por pantalla?" kind="Haz de ordenador" :icon="Monitor" color="green">
    <PredictExercise :rounds="outputs" />
  </RBlock>

  <RBlock id="faults" title="Encuentra el fallo" layout="ex" gate="e4" :total="3" heading="Encuentra el fallo" kind="Qué hay que arreglar" :icon="Wrench" color="blue">
    <PredictExercise :rounds="faults" />
  </RBlock>

  <RBlock id="decide" title="¿Qué pasa si…?" layout="ex" gate="e5" :total="3" heading="¿Qué pasa si…?" kind="Tres casos" :icon="CircleHelp" color="amber">
    <PredictExercise :rounds="decisions" />
  </RBlock>

  <RBlock id="lab" title="Compila y ejecuta" layout="ex" gate="e6" :total="3" heading="Compila y ejecuta" kind="Prueba las dos órdenes y mira la carpeta" :icon="SquareTerminal" color="cyan">
    <CompileLabExercise :rounds="lab" />
  </RBlock>

  <RBlock id="done" title="Práctica completada" layout="center">
    <div class="text-center">
      <span class="rt-tile rt-green rt-ink mx-auto"><Flag aria-hidden="true" /></span>
      <h2>Práctica completada</h2>
      <p>Ya sabes qué es un programa, qué es Java y cómo se lee un error del compilador.</p>
    </div>
    <RNext />
  </RBlock>
</template>
