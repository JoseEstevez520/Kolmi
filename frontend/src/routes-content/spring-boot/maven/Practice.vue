<script setup>
import { Archive, Blocks, Cloud, Code, FileCode2, Flag, FolderTree, HardDrive, Link2, List, Package, Play, Search, SquarePen, SquareTerminal, Stethoscope } from '@lucide/vue'
import RBlock from '../../../components/routes/RBlock.vue'
import RNext from '../../../components/routes/RNext.vue'
import RelateExercise from '../../../components/routes/RelateExercise.vue'
import OrderExercise from '../../../components/routes/OrderExercise.vue'
import PredictExercise from '../../../components/routes/PredictExercise.vue'
import BlocksExercise from '../../../components/routes/BlocksExercise.vue'
import LongExercise from '../../../components/routes/LongExercise.vue'
import { mcpUrl } from '../../../lib/mcp-clients.js'
import { longPrompt } from '../longPrompt.js'
import { ChromeLogo, MavenLogo } from '../../../components/routes/logos.js'
import TreeExercise from './TreeExercise.vue'

const pairs = [
  { id: 'dep', term: 'Dependencia', icon: Package, color: 'pink', desc: 'Una librería que tu proyecto necesita', why: 'Es algo que tu proyecto necesita, no un fichero tuyo.' },
  { id: 'pom', term: '`pom.xml`', icon: FileCode2, color: 'violet', desc: 'Donde se dice qué es tu proyecto y qué necesita', why: 'El `pom.xml` es lo que Maven lee.' },
  { id: 'jar', term: 'JAR', icon: Archive, color: 'amber', desc: 'Un solo fichero con los `.class` dentro', why: 'Un JAR es un fichero ya construido.' },
  { id: 'local', term: 'Repositorio local', icon: HardDrive, color: 'cyan', desc: 'La carpeta de tu ordenador con las copias descargadas', why: 'Está en tu ordenador, no en internet.' },
  { id: 'wrapper', term: '`mvnw`', icon: SquareTerminal, color: 'blue', desc: 'Viene en el proyecto y consigue el Maven que hace falta', why: 'Sirve para usar Maven sin instalarlo antes.' },
]

const files = [
  { name: 'pom.xml', answer: 'root', why: 'Es lo primero que Maven busca: está arriba del todo.' },
  { name: 'ProductoController.java', about: 'Una clase tuya, del paquete `com.ejemplo.tienda`', answer: 'package', why: 'Es código Java, y su paquete tiene que coincidir con las carpetas.' },
  { name: 'application.properties', answer: 'resources', why: 'Son ajustes: no es código Java.' },
  { name: 'inicio.html', about: 'Una página que la aplicación rellena antes de enviarla', answer: 'templates', why: 'Hay una carpeta para las páginas que la aplicación rellena.' },
  { name: 'logo.png', about: 'Una imagen que se envía tal cual', answer: 'static', why: 'Hay una carpeta para lo que se envía sin tocar.' },
  { name: 'PreciosTest.java', about: 'Código que comprueba que los precios salen bien', answer: 'test', why: 'Es una prueba, y las pruebas van separadas del código de la aplicación.' },
  { name: 'tienda-0.0.1-SNAPSHOT.jar', about: 'Lo acaba de crear `mvn package`', answer: 'target', why: '¿En qué carpeta deja Maven lo que genera?' },
]

const commands = [
  {
    ask: '`mvn compile`. ¿Qué hace Maven?',
    options: [
      { text: 'Compila, pasa las pruebas y empaqueta', ok: false, why: 'Se ejecutan las fases anteriores a la que pides, no las posteriores.' },
      { text: 'Compila el código', ok: true, why: 'De las cuatro, `compile` es la primera: después no sigue.' },
      { text: 'Borra `target`', ok: false, why: 'Para borrar está `clean`.' },
    ],
  },
  {
    ask: '`mvn package`',
    options: [
      { text: 'Solo crea el JAR', ok: false, why: 'Antes de llegar a `package` hay que pasar por las fases anteriores.' },
      { text: 'Compila, pasa las pruebas, crea el JAR y lo copia a `~/.m2`', ok: false, why: 'Copiarlo a `~/.m2` es `install`, que va después de `package`.' },
      { text: 'Compila, pasa las pruebas y crea el JAR', ok: true, why: 'Todo lo anterior a `package`, y `package`.' },
    ],
  },
  {
    ask: '`mvn clean install`',
    options: [
      { text: 'Borra `target` y después compila, prueba, empaqueta y copia a `~/.m2`', ok: true, why: 'Primero `clean`; después `install` con todas las anteriores.' },
      { text: 'Instala Maven desde cero', ok: false, why: '`install` es una fase de tu proyecto, no instala Maven.' },
      { text: 'Borra `~/.m2` y vuelve a descargar todo', ok: false, why: '`clean` borra `target`, la carpeta de lo generado.' },
    ],
  },
  {
    ask: 'Ejecutas `mvn package` y **una prueba falla**. ¿Qué pasa con el JAR?',
    options: [
      { text: 'Se crea igual, con un aviso', ok: false, why: 'Las fases van en orden y no se salta una que falla.' },
      { text: 'No se crea: Maven se para en `test`', ok: true, why: '`package` va después de `test`.' },
      { text: 'Se crea sin la clase que falla', ok: false, why: 'Maven no quita piezas de tu aplicación.' },
    ],
  },
]

const startSteps = [
  { text: 'Escribes la dependencia en el `pom.xml`', color: 'violet', icon: SquarePen, why: 'Maven solo puede traer lo que ya está escrito en el `pom.xml`.' },
  { text: 'Ejecutas `./mvnw spring-boot:run`', color: 'blue', icon: SquareTerminal, why: 'Es lo que pone en marcha todo lo demás.' },
  { text: 'Maven descarga lo que falta y prepara tu código', color: 'cyan', icon: Cloud, why: 'La aplicación necesita las librerías antes de poder arrancar.' },
  { text: 'La aplicación arranca y Tomcat espera en el `8080`', color: 'green', icon: Play, why: 'Solo arranca cuando Maven ya lo ha dejado todo listo.' },
  { text: 'Abres la dirección en el navegador', color: 'pink', icon: ChromeLogo, why: 'Para que contesten, ya tiene que haber algo esperando.' },
]

const blocks = [
  {
    ask: 'Primera línea de una clase que está en `src/main/java/com/ejemplo/tienda/`.',
    answer: ['package', 'com.ejemplo.tienda', ';'],
    extra: ['src.main.java', 'class'],
    traps: { 'src.main.java': 'El paquete se cuenta desde dentro de `src/main/java`.', class: '`class` va después, al escribir la clase.' },
    why: 'La palabra que dice el paquete, el paquete con puntos en vez de barras, y el cierre.',
  },
  {
    ask: 'Arranca la aplicación mientras programas, sin tener Maven instalado.',
    answer: ['./mvnw', 'spring-boot:run'],
    extra: ['mvn', 'package'],
    traps: { mvn: '`mvn` usa el Maven instalado en el ordenador, y no hay ninguno.', package: '`package` construye el JAR, pero no arranca nada.' },
    why: 'Primero lo que viene dentro del proyecto, y después la tarea que arranca.',
  },
  {
    ask: 'Ya has empaquetado. Ejecuta el JAR.',
    answer: ['java', '-jar', 'target/tienda-0.0.1-SNAPSHOT.jar'],
    extra: ['javac', 'pom.xml'],
    traps: { javac: '`javac` compila. El JAR ya está compilado.', 'pom.xml': 'El `pom.xml` es para Maven. Aquí ejecutas el resultado.' },
    why: 'El programa que arranca la JVM, la opción para un JAR y dónde está el fichero.',
  },
]

// The long exercise: its project and full statement are in the backend (app/exercise_files), where
// the agent reads them from.
const prompt = longPrompt({ topic: 'El proyecto: Maven y su estructura', exercise: 'spring-boot/primer-proyecto', mcpUrl: mcpUrl() })
const todos = [
  'Una ruta nueva, `/saludo`.',
  'Que la aplicación espere en el puerto `9090`.',
  'La clase `Producto`, y una ruta `/oferta` que crea uno y contesta con sus datos.',
]

const pomDecisions = [
  {
    ask: 'El `pom.xml` pide `spring-boot-starter-web` y no escribe ninguna versión. No falla. ¿Por qué?',
    code: `<parent>
    <artifactId>spring-boot-starter-parent</artifactId>
</parent>
<dependencies>
    <dependency>
        <artifactId>spring-boot-starter-web</artifactId>
    </dependency>
</dependencies>`,
    lang: 'xml',
    file: 'pom.xml',
    options: [
      { text: 'El `parent` es un `pom.xml` de Spring Boot que ya trae versiones que encajan', ok: true, why: 'El tuyo hereda de él, y ahí ya están elegidas las versiones.' },
      { text: 'Maven usa siempre la versión más antigua', ok: false, why: 'Maven no adivina: la versión tiene que salir de algún sitio.' },
      { text: '`java.version` dice también la versión de las librerías', ok: false, why: '`java.version` dice con qué versión de Java se compila, no la de las librerías.' },
    ],
  },
  {
    ask: 'Añades una dependencia nueva y ejecutas `./mvnw package`. La librería no está en tu ordenador. ¿De dónde sale?',
    options: [
      { text: 'Maven la busca en `~/.m2` y, si no está, la descarga del repositorio central y guarda una copia', ok: true, why: 'Primero el repositorio local; si no, el central, y la copia se queda en el local.' },
      { text: 'Falla: hay que descargarla a mano antes', ok: false, why: 'Maven lee el `pom.xml` y las descarga.' },
      { text: 'Maven la crea a partir de tu código', ok: false, why: 'Las librerías las hacen otros: Maven solo las trae.' },
    ],
  },
  {
    ask: 'En las coordenadas de tu proyecto, ¿qué dato dice **cómo se llama**?',
    options: [
      { text: '`groupId`', ok: false, why: 'Ese dice quién lo hace.' },
      { text: '`artifactId`', ok: true, why: '`artifactId` es el nombre; `groupId` es quién lo hace, y `version` cuál es.' },
      { text: '`SNAPSHOT`', ok: false, why: 'Eso va en la versión, y quiere decir «en desarrollo».' },
    ],
  },
]

const broken = [
  {
    ask: 'La clase principal está en `com.ejemplo.tienda`. Pones en `com.ejemplo.otro` una clase con una ruta (`@GetMapping`). La aplicación arranca, pero esa ruta da `404`. ¿Por qué?',
    options: [
      { text: 'Spring no lo ha encontrado: ese paquete no cuelga del de la clase principal', ok: true, why: 'Spring busca en el paquete de la clase principal y en los que cuelgan de él.' },
      { text: 'No puede haber dos paquetes en un proyecto', ok: false, why: 'Puede haber los que quieras.' },
      { text: 'Un `404` quiere decir que Tomcat no ha arrancado', ok: false, why: 'Si no hubiera nadie esperando, no llegaría ningún `404`.' },
    ],
  },
  {
    ask: 'Cambias a mano un fichero dentro de `target` y ejecutas `mvn clean package`. ¿Qué queda de tu cambio?',
    options: [
      { text: 'Se mantiene en el JAR', ok: false, why: 'Fíjate en lo que hace `clean` antes de nada.' },
      { text: 'Nada: `clean` borra `target` y todo se genera de nuevo', ok: true, why: 'Por eso en `target` no se edita.' },
      { text: 'Maven lo copia a `src`', ok: false, why: 'Maven genera `target` a partir de `src`, nunca al revés.' },
    ],
  },
  {
    ask: 'Tu código usa una librería y al compilar Java no la encuentra. No está en el `pom.xml`. ¿Qué haces?',
    options: [
      { text: 'Descargas su JAR y lo copias dentro de `target`', ok: false, why: '`target` es lo que Maven genera, y se borra.' },
      { text: 'La añades como dependencia en el `pom.xml`', ok: true, why: 'Maven la descarga, con todo lo que necesite.' },
      { text: 'La añades en `application.properties`', ok: false, why: 'Ese fichero es para ajustes de tu aplicación, no para pedir librerías.' },
    ],
  },
]
</script>

<template>
  <RBlock id="intro" title="Práctica" layout="center">
    <div class="text-center">
      <MavenLogo class="mx-auto mb-5 !size-16" />
      <h1>Práctica</h1>
      <p>Siete ejercicios. Cada uno abre el siguiente.</p>
    </div>
  </RBlock>

  <RBlock id="relate" title="Relaciona" layout="ex" gate="e1" :total="5" heading="Relaciona" kind="Cada palabra con lo que es" :icon="Link2" color="violet">
    <RelateExercise :pairs="pairs" />
  </RBlock>

  <RBlock id="tree" title="¿Dónde va?" layout="ex" gate="e2" :total="7" heading="¿Dónde va?" kind="Toca la carpeta" :icon="FolderTree" color="amber">
    <TreeExercise :files="files" />
  </RBlock>

  <RBlock id="commands" title="¿Qué hace esa orden?" layout="ex" gate="e3" :total="4" heading="¿Qué hace esa orden?" kind="Piensa en las fases" :icon="Search" color="blue">
    <PredictExercise :rounds="commands" />
  </RBlock>

  <RBlock id="order" title="Hasta ver la página" layout="ex" gate="e4" :total="1" heading="Hasta ver la página" kind="Ordena los pasos" :icon="List" color="pink">
    <OrderExercise :steps="startSteps" explanation="Se pide en el `pom.xml`, se ejecuta la orden, Maven descarga lo que falta, la aplicación arranca y ya se le puede pedir una página." />
  </RBlock>

  <RBlock id="blocks" title="Móntalo con piezas" layout="ex" gate="e5" :total="3" heading="Móntalo con piezas" kind="Sobran algunas" :icon="Blocks" color="cyan">
    <BlocksExercise :rounds="blocks" />
  </RBlock>

  <RBlock id="pom" title="Lee el pom.xml" layout="ex" gate="e6" :total="3" heading="Lee el pom.xml" kind="Qué dice y de dónde sale" :icon="FileCode2" color="amber">
    <PredictExercise :rounds="pomDecisions" />
  </RBlock>

  <RBlock id="broken" title="Algo no va" layout="ex" gate="e7" :total="3" heading="Algo no va" kind="Encuentra la causa" :icon="Stethoscope" color="green">
    <PredictExercise :rounds="broken" />
  </RBlock>

  <RBlock id="long" title="En tu ordenador" layout="ex" heading="En tu ordenador" kind="Tu primer proyecto de verdad, con tu agente. Opcional" :icon="Code" color="violet">
    <LongExercise statement="Una tienda que solo contesta en `/`. Tu agente la monta y tú haces tres cosas." :todos="todos" :prompt="prompt" />
  </RBlock>

  <RBlock id="done" title="Práctica completada" layout="center">
    <div class="text-center">
      <span class="rt-tile rt-green rt-ink mx-auto"><Flag aria-hidden="true" /></span>
      <h2>Práctica completada</h2>
      <p>Ya sabes moverte por un proyecto de Spring Boot.</p>
    </div>
    <RNext />
  </RBlock>
</template>
