<script setup>
import { BookOpen, Box, CircleHelp, Hammer, Plug, Search, Shapes, Zap } from '@lucide/vue'
import RBlock from '../../../components/routes/RBlock.vue'
import RNext from '../../../components/routes/RNext.vue'
import RScene from '../../../components/routes/RScene.vue'
import RText from '../../../components/routes/RText.vue'
import QuizExercise from '../../../components/routes/QuizExercise.vue'
import PredictExercise from '../../../components/routes/PredictExercise.vue'
import { JavaLogo, SpringLogo } from '../../../components/routes/logos.js'
import ClassFigure from './ClassFigure.vue'
import ObjectFigure from './ObjectFigure.vue'
import MethodFigure from './MethodFigure.vue'
import ConstructorFigure from './ConstructorFigure.vue'
import DependencyFigure from './DependencyFigure.vue'
import InterfaceFigure from './InterfaceFigure.vue'
import SwapFigure from './SwapFigure.vue'

// «El Java que hace falta»: only the five pieces that Spring Boot code is made of.
const pieces = [
  { name: 'Clase', icon: Shapes, color: 'violet' },
  { name: 'Objeto', icon: Box, color: 'cyan' },
  { name: 'Método', icon: Zap, color: 'amber' },
  { name: 'Constructor', icon: Hammer, color: 'pink' },
  { name: 'Interfaz', icon: Plug, color: 'green' },
]
const classes = [
  'Un programa guarda datos en **variables**: un nombre con un valor. En Java cada una dice además su **tipo|green**, qué datos admite. El `=` guarda lo de la derecha, y el `;` cierra la línea.',
  'Una tienda tiene muchos productos. Con tres ya hay un montón de datos sueltos, y nada dice cuáles van **juntos**.',
  'Una **clase|violet** los junta: describe qué datos tiene una cosa. Cada dato de una clase es un **atributo**.',
]
const objects = [
  'La clase solo es la descripción: de momento no hay **ningún** producto. Una línea que empieza por `//` es una nota para quien lee, y Java la ignora.',
  '`new` crea uno: un **objeto|cyan** (o **instancia**). La variable `teclado`, de tipo `Producto`, se refiere a él. Nace sin texto (`null`, «nada») y con el número a `0`.',
  'Con un **punto** entras en el objeto para cambiar o leer un atributo.',
  'Otro `new`, **otro objeto|pink**, con sus propios atributos.',
  'Cambiar uno **no toca** al otro. Una clase, y todos los objetos que quieras.',
]
const methods = [
  'Un objeto también hace cosas. Un **método|amber** es un trozo de código con nombre, dentro de una clase (no es el «método» de HTTP, como `GET`). El `+` une textos.',
  'Con `teclado.presentar();` lo **llamas**: se ejecuta con los datos de ese objeto.',
  'El mismo método, llamado en otro objeto, usa los datos de **ese** otro.',
  'Entre los paréntesis puede recibir datos, los **parámetros|blue**. Este recibe un `int` llamado `unidades`.',
  '`return` **entrega un resultado** a quien llamó, y delante del nombre va su tipo: `int`. Con números, `*` multiplica y `+` suma. Si un método no entrega nada, delante pone `void`.',
  '¿Te suena? `saludo()` es un método que entrega un `String`. Cuando llega `/saludo`, **Spring|green** lo llama en un objeto de tu clase y envía lo que entrega.',
]
const constructors = [
  'Con `new Producto()` el objeto nace **vacío**. Si olvidas rellenarlo, nada te avisa.',
  'Un **constructor|pink** es un bloque que se ejecuta **justo al hacer** `new`. Se llama igual que la clase y no lleva tipo delante.',
  '`this.nombre` es el atributo **de este objeto**. `nombre` a secas es el parámetro que te acaban de pasar.',
  'Ahora el objeto nace completo: los datos van en el `new`, en el mismo orden que en el constructor.',
  'Y `new Producto()`, sin datos, **ya no compila**. (A una clase sin ningún constructor, Java le pone uno vacío. Al escribir el tuyo, ese desaparece.)',
]
const dependency = [
  'Los objetos se usan unos a otros. Un `Avisador` manda avisos, y para eso usa un objeto `Correo`, que tiene el método `enviar`.',
  'Puede crearlo él mismo con `new`. Pero así queda **atado** a ese `Correo`: para darle otro hay que cambiar el código de `Avisador`.',
  'La otra forma: **lo recibe por el constructor**. `private`: solo el código de esta clase toca ese atributo (`public` es lo contrario, se usa desde fuera). `final`: se le da valor una vez y ya no cambia.',
  'Ahora alguien de fuera lo crea y se lo pasa. Lo que un objeto necesita para trabajar se llama **dependencia|blue**: `Correo` es la de `Avisador`.',
]
const interfaces = [
  'Ahora quieres avisar por **SMS** y tienes una clase `Sms`. Pero el constructor pide un `Correo`, y un `Sms` no lo es.',
  'Mira lo que hace `Avisador`: le da igual **qué** sea. Solo necesita algo que tenga un método `enviar`.',
  'Una **interfaz|green** dice **qué métodos** tiene que haber, sin su código. Como no tiene código, no se puede hacer `new` de ella.',
  '`implements` es el compromiso de una clase: «tengo esos métodos», escritos con `public`. Si falta uno, no compila. `@Override` marca el método que cumple el de la interfaz.',
  '`Correo` la implementa igual. Una interfaz también es un **tipo**: donde se pide un `Mensajero`, como ahora en `Avisador`, vale **cualquier** objeto cuya clase la implemente.',
]

const midCode = `Producto a = new Producto();
Producto b = new Producto();
a.precio = 10;
b.precio = 20;
a.precio = 30;
System.out.println(b.precio);`
const mid = [
  {
    ask: '`Producto` tiene un atributo `int precio`. ¿Qué escribe este trozo?',
    code: midCode,
    grid: 'grid-cols-3',
    mono: true,
    options: [
      { text: '30', ok: false, why: 'Ese `30` se guardó en el objeto de `a`. Cada `new` crea un objeto aparte.' },
      { text: '20', ok: true, why: '`b` es otro objeto: lo que se hace con `a` no lo toca.' },
      { text: '0', ok: false, why: '`0` es el valor al nacer, pero luego se cambió el precio de `b`.' },
    ],
  },
]
const options = [
  { text: 'Porque así `Avisador` crea él mismo el objeto que más le convenga', ok: false, why: 'Al revés: lo recibe ya creado. No hace ningún `new`.' },
  { text: 'Porque puedes pasarle cualquier objeto que implemente `Mensajero` sin cambiar su código', ok: true, why: '`Avisador` solo depende de la interfaz. Quién la cumple se decide fuera.' },
  { text: 'Porque una interfaz ya trae escrito el código que envía', ok: false, why: 'La interfaz solo dice qué métodos tiene que haber. El código está en las clases que la implementan.' },
  { text: 'Porque sin interfaz no se puede pasar un objeto a un constructor', ok: false, why: 'Sí se puede: antes le pasabas un `Correo`. Lo que pasa es que entonces solo valía un `Correo`.' },
]
const recap = [
  'Una **clase|violet** describe; cada `new` crea un **objeto|cyan** con sus propios atributos.',
  'Un **método|amber** es lo que el objeto hace: puede recibir parámetros y entregar un resultado con `return`.',
  'El **constructor|pink** deja el objeto listo al nacer, y por él puede recibir sus **dependencias|blue**.',
  'Una **interfaz|green** dice qué métodos tiene que haber, y vale cualquier clase que la implemente.',
]
</script>

<template>
  <RBlock id="intro" title="El Java que hace falta" layout="center">
    <div class="text-center">
      <JavaLogo class="mx-auto mb-6 !size-24" />
      <h1>El Java que hace falta</h1>
      <p>No es todo Java: son las cinco piezas de las que está hecho el código de Spring Boot.</p>
      <ul class="mt-6 flex flex-wrap justify-center gap-x-6 gap-y-3">
        <li v-for="(p, i) in pieces" :key="p.name" class="rt-appear flex items-center gap-2 font-semibold" :class="`rt-${p.color}`" :style="{ animationDelay: `${i * 0.12}s` }">
          <component :is="p.icon" class="size-6 rt-ink" aria-hidden="true" />{{ p.name }}
        </li>
      </ul>
    </div>
  </RBlock>

  <RScene id="classes" title="Clases" :says="classes" v-slot="{ step }">
    <ClassFigure :step="step" />
  </RScene>

  <RScene id="objects" title="Objetos" :says="objects" v-slot="{ step }">
    <ObjectFigure :step="step" />
  </RScene>

  <RBlock id="mid" title="Sigue los objetos" layout="ex" gate="q1" :total="1" heading="Sigue los objetos" kind="Antes de seguir" :icon="Search" color="cyan">
    <PredictExercise :rounds="mid" />
  </RBlock>

  <RScene id="methods" title="Métodos" :says="methods" v-slot="{ step }">
    <MethodFigure :step="step" />
  </RScene>

  <RScene id="constructors" title="Constructores" :says="constructors" v-slot="{ step }">
    <ConstructorFigure :step="step" />
  </RScene>

  <RScene id="dependency" title="Un objeto que necesita otro" :says="dependency" v-slot="{ step }">
    <DependencyFigure :step="step" />
  </RScene>

  <RScene id="interfaces" title="Interfaces" :says="interfaces" v-slot="{ step }">
    <InterfaceFigure :step="step" />
  </RScene>

  <RBlock id="swap" title="Cambia la pieza" layout="figure">
    <h2 class="text-center">Cambia la pieza</h2>
    <p class="text-center">El mismo <code class="rt-code">Avisador</code>, sin tocar una línea. Prueba las dos.</p>
    <SwapFigure class="mt-4" />
  </RBlock>

  <RBlock id="bridge" title="Y aquí entra Spring" layout="center">
    <div class="text-center">
      <SpringLogo class="mx-auto mb-5 !size-16" />
      <h2>Y aquí entra Spring</h2>
      <p>Alguien tiene que crear esos objetos y pasárselos unos a otros. Aquí lo has hecho tú, con <code class="rt-code">new</code>.</p>
      <p>En una aplicación con muchas clases, eso lo puede hacer <span class="rt-w rt-green">Spring</span> por ti. Tiene su propio tema.</p>
    </div>
  </RBlock>

  <RBlock id="check" title="Comprueba la idea" layout="ex" gate="q2" :total="1" heading="Comprueba la idea" kind="Una sola respuesta es la buena" :icon="CircleHelp" color="blue">
    <QuizExercise question="¿Por qué conviene que `Avisador` reciba un `Mensajero` por el constructor?" :options="options" />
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
