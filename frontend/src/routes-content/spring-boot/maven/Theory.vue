<script setup>
import { BookOpen, CircleHelp } from '@lucide/vue'
import RBlock from '../../../components/routes/RBlock.vue'
import RNext from '../../../components/routes/RNext.vue'
import RScene from '../../../components/routes/RScene.vue'
import RText from '../../../components/routes/RText.vue'
import QuizExercise from '../../../components/routes/QuizExercise.vue'
import { MavenLogo } from '../../../components/routes/logos.js'
import DependenciesFigure from './DependenciesFigure.vue'
import PomFigure from './PomFigure.vue'
import RepositoryFigure from './RepositoryFigure.vue'
import TreeFigure from './TreeFigure.vue'
import PhasesFigure from './PhasesFigure.vue'
import PhasesPlayer from './PhasesPlayer.vue'

// «El proyecto: Maven y su estructura»: why Maven, what the pom.xml says, where libraries come
// from, where each file goes and how the project is built and started.
const why = [
  'Tu aplicación usa librerías hechas por otros, como Spring. Las que tu proyecto necesita son sus **dependencias|pink**. (La misma palabra que en Java: algo que se necesita.)',
  'Cada librería llega en un **JAR**: un solo fichero que lleva dentro sus `.class`.',
  'Y cada una **necesita otras**, que necesitan otras. Descargarlas a mano, con versiones que encajen, no acaba nunca.',
  '**Maven** lo hace por ti: tú dices qué necesitas y él descarga eso y todo lo que arrastra. Además **construye** el proyecto: lo compila y lo empaqueta.',
]
const pom = [
  'Se lo dices en un fichero del proyecto, `pom.xml`. Está en **XML**: datos entre etiquetas, que se abren `<así>` y se cierran `</así>`.',
  'Primero, cuál es **tu** proyecto: `groupId` (quién lo hace), `artifactId` (cómo se llama) y `version`. Son sus **coordenadas**. `SNAPSHOT` quiere decir «en desarrollo».',
  '`java.version` dice con qué versión de Java se compila.',
  'Cada **dependencia|pink** se pide con sus coordenadas. Esta es el **starter** para hacer webs. (En proyectos con Spring Boot 3 se llama `spring-boot-starter-web`.)',
  '¿Y su versión? No hace falta: el `parent` es un `pom.xml` de Spring Boot del que el tuyo **hereda**, y ahí ya están elegidas versiones que encajan.',
  'Un **plugin** añade tareas a Maven. El de Spring Boot sabe **arrancar** tu aplicación y empaquetarla para que se ejecute sola.',
]
const repository = [
  'Maven busca primero en tu **repositorio local|cyan**: una carpeta de tu ordenador, `~/.m2` (`~` es tu carpeta de usuario).',
  'Si ahí no está, lo descarga del **repositorio central|blue**, un almacén de librerías en internet.',
  'Y guarda una **copia** en el local. (En Spring, «repositorio» nombra además otra cosa, que tiene su tema.)',
  'La próxima vez no descarga nada: usa la copia, también desde otros proyectos tuyos.',
]
const structure = [
  'Los proyectos Maven se ordenan **igual**. En la raíz, la carpeta de arriba del todo, está el `pom.xml`.',
  'Tu código va en `src/main/java`, en **paquetes**: carpetas que agrupan clases. Cada fichero empieza diciendo en cuál está, y tiene que coincidir con las carpetas.',
  'La clase de `main` lleva `@SpringBootApplication` y va arriba del paquete: Spring busca tus otras clases **en ese paquete y en los que cuelgan de él**.',
  'En `src/main/resources` va lo que **no es código Java**. Ahí está `application.properties`.',
  'También `templates`, las páginas HTML que la aplicación **rellena** antes de enviarlas, y `static`, los ficheros que se envían **tal cual**, como las imágenes.',
  'En `src/test/java` van las **pruebas**: código que comprueba que tu aplicación hace lo que tiene que hacer.',
  '`target` la crea Maven, y deja ahí los `.class` y el JAR. **No se edita nada**: se puede borrar y volver a generar.',
]
const phases = [
  'A Maven se le pide con `mvn` y el nombre de una **fase|violet**. Las fases van en orden. Estas cuatro son las que más vas a ver (hay otras entre medias).',
  '`compile` compila tu código: los `.class` quedan en `target`.',
  '`test` ejecuta tus pruebas.',
  '`package` mete tu aplicación en un **JAR**, dentro de `target`.',
  '`install` copia ese JAR a tu repositorio local, para que lo puedan usar otros proyectos tuyos.',
  'Lo importante: pedir una fase **ejecuta antes todas las anteriores**. `mvn package` compila, prueba y empaqueta. Si algo falla, se para ahí.',
  'Aparte está `clean`, que **borra** `target`. Se suelen pedir juntos: `mvn clean package` empieza de cero.',
]
const options = [
  { text: 'Falla: sin `target` no hay ningún `.class`', ok: false, why: '`target` no hace falta de partida: la genera Maven al construir.' },
  { text: 'Maven descarga lo que falte, compila, pasa las pruebas y crea `target` con el JAR', ok: true, why: '`package` ejecuta antes las fases anteriores, y las dependencias salen del `pom.xml`.' },
  { text: 'Crea el JAR sin compilar, porque solo le has pedido `package`', ok: false, why: 'Pedir una fase ejecuta antes todas las anteriores.' },
  { text: 'Antes tiene que descargar a mano las librerías que usas', ok: false, why: 'Maven lee el `pom.xml` y las descarga.' },
]
const recap = [
  'El `pom.xml` dice qué es tu proyecto y qué **dependencias|pink** necesita. **Maven** las trae.',
  'El código va en `src/main/java`, lo demás en `src/main/resources`, y `target` lo genera Maven.',
  'Pedir una **fase|violet** ejecuta también las anteriores: compile, test, package, install.',
]
</script>

<template>
  <RBlock id="intro" title="El proyecto: Maven y su estructura" layout="center">
    <div class="text-center">
      <MavenLogo class="mx-auto mb-6 !size-24" />
      <h1>El proyecto: Maven y su estructura</h1>
      <p>Quién trae las librerías, dónde va cada fichero y cómo se arranca todo.</p>
    </div>
  </RBlock>

  <RScene id="why" title="Por qué Maven" :says="why" v-slot="{ step }">
    <DependenciesFigure :step="step" />
  </RScene>

  <RScene id="pom" title="El pom.xml" :says="pom" v-slot="{ step }">
    <PomFigure :step="step" />
  </RScene>

  <RScene id="repository" title="De dónde salen las librerías" :says="repository" v-slot="{ step }">
    <RepositoryFigure :step="step" />
  </RScene>

  <RScene id="structure" title="Dónde va cada cosa" :says="structure" v-slot="{ step }">
    <TreeFigure :step="step" />
  </RScene>

  <RScene id="phases" title="Construir el proyecto" :says="phases" v-slot="{ step }">
    <PhasesFigure :step="step" />
  </RScene>

  <RBlock id="run" title="Arrancarlo" layout="figure">
    <h2 class="text-center">Arrancarlo</h2>
    <p class="text-center"><RText text="`mvnw` es el **wrapper** de Maven: un fichero con órdenes que viene dentro del proyecto y descarga el Maven que hace falta. Así no tienes que instalarlo. Se usa como `./mvnw` (en Windows, `mvnw.cmd`)." /></p>
    <PhasesPlayer class="mt-5" />
  </RBlock>

  <RBlock id="check" title="Comprueba la idea" layout="ex" gate="q1" :total="1" heading="Comprueba la idea" kind="Una sola respuesta es la buena" :icon="CircleHelp" color="blue">
    <QuizExercise question="Pasas tu proyecto, sin la carpeta `target`, a otra persona. Ejecuta `./mvnw package`. ¿Qué pasa?" :options="options" />
  </RBlock>

  <RBlock id="recap" title="Lo que te llevas" layout="center">
    <span class="rt-tile"><BookOpen class="rt-pink rt-ink !size-11" aria-hidden="true" /></span>
    <h2>Lo que te llevas</h2>
    <ul class="grid gap-3">
      <li v-for="r in recap" :key="r" class="text-lg leading-relaxed text-fg-secondary"><RText :text="r" /></li>
    </ul>
    <RNext />
  </RBlock>
</template>
