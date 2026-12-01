<script setup>
import { Blocks, Box, FileCheck, Flag, Hammer, Keyboard, Link2, Plug, Search, Shapes, SquarePen, Zap } from '@lucide/vue'
import RBlock from '../../../components/routes/RBlock.vue'
import RNext from '../../../components/routes/RNext.vue'
import RelateExercise from '../../../components/routes/RelateExercise.vue'
import SortExercise from '../../../components/routes/SortExercise.vue'
import PredictExercise from '../../../components/routes/PredictExercise.vue'
import GapsExercise from '../../../components/routes/GapsExercise.vue'
import BlocksExercise from '../../../components/routes/BlocksExercise.vue'
import { JavaLogo } from '../../../components/routes/logos.js'

const pairs = [
  { id: 'class', term: 'Clase', icon: Shapes, color: 'violet', desc: 'Describe qué datos tiene una cosa y qué sabe hacer', why: 'La clase es la descripción, no una cosa concreta.' },
  { id: 'object', term: 'Objeto', icon: Box, color: 'cyan', desc: 'Uno concreto, creado con `new`', why: 'Un objeto es algo concreto, con sus propios valores.' },
  { id: 'attr', term: 'Atributo', icon: SquarePen, color: 'blue', desc: 'Un dato que guarda cada objeto', why: 'Un atributo es un dato: no hace nada.' },
  { id: 'method', term: 'Método', icon: Zap, color: 'amber', desc: 'Código con nombre que se ejecuta cuando se llama', why: 'Un método es código que se ejecuta al llamarlo.' },
  { id: 'ctor', term: 'Constructor', icon: Hammer, color: 'pink', desc: 'Lo que se ejecuta al hacer `new` y deja el objeto listo', why: 'El constructor solo actúa cuando nace el objeto.' },
]

const who = [
  { text: 'Dice qué métodos tiene que haber, sin su código', answer: 'interface', why: 'Solo el compromiso, sin ningún código: no es una descripción con su código ni algo ya creado.' },
  { text: '`teclado`, con su precio a `25`', answer: 'object', why: 'Tiene valores concretos: es algo ya creado.' },
  { text: '`Producto`, donde se escriben sus atributos y el código de sus métodos', answer: 'class', why: 'Es la descripción, con el código dentro.' },
  { text: 'Nace cada vez que se escribe `new`', answer: 'object', why: '`new` crea una cosa concreta.' },
  { text: 'Una clase se compromete con ella usando `implements`', answer: 'interface', why: '`implements` va seguido de lo que la clase se compromete a cumplir.' },
]
const kinds = [
  { id: 'class', label: 'Clase', icon: Shapes },
  { id: 'object', label: 'Objeto', icon: Box },
  { id: 'interface', label: 'Interfaz', icon: Plug },
]

const product = `public class Producto {
    String nombre;
    int precio;
    public Producto(String nombre, int precio) {
        this.nombre = nombre;
        this.precio = precio;
    }
    int precioDe(int unidades) {
        return precio * unidades;
    }
}`
const outputs = [
  {
    ask: 'Con esta clase, ¿qué escribe el trozo de abajo?',
    code: `${product}\n\n// En main:\nProducto taza = new Producto("Taza", 4);\nSystem.out.println(taza.precioDe(5));`,
    grid: 'grid-cols-3',
    mono: true,
    options: [
      { text: '4', ok: false, why: '`precioDe` no entrega el precio a secas. Mira lo que hace con `unidades`.' },
      { text: '9', ok: false, why: 'El `*` multiplica, no suma.' },
      { text: '20', ok: true, why: '`precio` vale `4`, `unidades` vale `5`, y `return` entrega `4 * 5`.' },
    ],
  },
  {
    ask: 'La misma clase. ¿Y ahora?',
    code: `Producto uno = new Producto("Lápiz", 1);\nProducto dos = new Producto("Libro", 12);\nuno.precio = 2;\nSystem.out.println(dos.nombre + ": " + dos.precioDe(2));`,
    grid: 'grid-cols-3',
    mono: true,
    options: [
      { text: 'Libro: 24', ok: true, why: '`dos` usa sus propios atributos: `12 * 2`.' },
      { text: 'Lápiz: 4', ok: false, why: 'El método se llama en `dos`, así que usa los datos de `dos`.' },
      { text: 'Libro: 4', ok: false, why: 'El `2` se guardó en `uno`. El precio de `dos` no ha cambiado.' },
    ],
  },
]

const setup = `// Lo que hay escrito:
public class Producto {
    String nombre;
    public Producto(String nombre) { this.nombre = nombre; }
}

public interface Mensajero { void enviar(String texto); }

public class Sms implements Mensajero {
    @Override
    public void enviar(String texto) { System.out.println(texto); }
}`
const right = (text, why) => ({ text, ok: true, why })
const wrong = (text, why) => ({ text, ok: false, why })
const compiles = [
  { ask: 'Con lo que hay escrito arriba, ¿compila esta línea?\n`Producto p = new Producto();`', code: setup, grid: 'grid-cols-2', options: [wrong('Compila', 'Mira qué pide el constructor de `Producto`.'), right('No compila', 'Al escribir un constructor propio, el vacío desaparece. Este pide un texto.')] },
  { ask: '`Producto p = new Producto("Cable");`', code: setup, grid: 'grid-cols-2', options: [right('Compila', 'Le pasas el texto que pide el constructor.'), wrong('No compila', 'Compara lo que pide el constructor con lo que se le pasa.')] },
  { ask: '`Mensajero m = new Sms();`', code: setup, grid: 'grid-cols-2', options: [right('Compila', '`Sms` implementa `Mensajero`, así que una variable de ese tipo puede referirse a un `Sms`.'), wrong('No compila', 'Fíjate en la línea de `Sms` que dice `implements`.')] },
  { ask: '`Mensajero m = new Mensajero();`', code: setup, grid: 'grid-cols-2', options: [wrong('Compila', '¿Qué código tendría ese objeto al llamar a `enviar`?'), right('No compila', '`Mensajero` es una interfaz: no tiene código, y no se puede hacer `new` de ella.')] },
  {
    ask: '¿Compila esta clase nueva?',
    code: `public class Paloma implements Mensajero {\n    public void volar() { }\n}`,
    grid: 'grid-cols-2',
    options: [wrong('Compila', '`implements` obliga a algo. Mira qué métodos pide `Mensajero`.'), right('No compila', 'Se compromete con `Mensajero` y le falta el método `enviar`.')],
  },
]

const blocks = [
  {
    ask: 'Crea un `Producto` en la variable `cable`. Su constructor pide nombre y precio: es un cable de `5`.',
    answer: ['Producto', 'cable', '=', 'new', 'Producto', '(', '"Cable"', ',', '5', ')', ';'],
    extra: ['void', 'class'],
    traps: { void: '`void` va delante de un método que no entrega nada.', class: '`class` sirve para escribir una clase, no para crear un objeto.' },
    why: 'Primero el tipo y el nombre de la variable; a la derecha del `=`, el `new` con sus datos en orden.',
  },
  {
    ask: 'Dentro de un método `precioConEnvio`, entrega el precio más `3`.',
    answer: ['return', 'precio', '+', '3', ';'],
    extra: ['void', '*'],
    traps: { void: '`void` dice que no se entrega nada, y aquí hay que entregar.', '*': 'El `*` multiplica.' },
    why: 'Primero la palabra que entrega, después lo que se entrega, y el cierre.',
  },
  {
    ask: 'Escribe la primera línea de una clase `Aviso` que cumple la interfaz `Mensajero`.',
    answer: ['public', 'class', 'Aviso', 'implements', 'Mensajero', '{'],
    extra: ['interface', 'new'],
    traps: { interface: '`Aviso` es una clase: tiene el código.', new: '`new` crea objetos.' },
    why: 'Primero se dice que es una clase y cómo se llama, y después con qué se compromete.',
  },
]

const book = `public class Libro {
    [[type]] titulo;
    int paginas;

    public [[ctor]](String titulo, int paginas) {
        [[self]].titulo = titulo;
        this.paginas = paginas;
    }

    int minutos() {
        [[ret]] paginas * 2;
    }
}`
const bookGaps = {
  type: { accept: ['String'], why: 'El título es un texto. Cuidado con las mayúsculas.', width: 8 },
  ctor: { accept: ['Libro'], why: 'Un constructor se llama igual que algo que está escrito en la primera línea.', width: 7 },
  self: { accept: ['this'], why: 'La palabra que significa «este objeto».', width: 6 },
  ret: { accept: ['return'], why: '`minutos` dice `int` delante: tiene que entregar un número.', width: 8 },
}

const greet = `public interface Saludo {
    String saludar(String nombre);
}

public class SaludoCorto [[impl]] Saludo {
    @Override
    public [[type]] saludar(String nombre) {
        return "Hola, " [[join]] nombre;
    }
}

public class Portero {
    private final [[need]] saludo;

    public Portero(Saludo saludo) {
        this.saludo = [[value]];
    }
}`
const greetGaps = {
  impl: { accept: ['implements'], why: 'La palabra con la que una clase se compromete con una interfaz.', width: 12 },
  type: { accept: ['String'], why: 'Tiene que entregar lo mismo que pide la interfaz.', width: 8 },
  join: { accept: ['+'], why: '¿Con qué signo se unen dos textos?', width: 3 },
  need: { accept: ['Saludo'], why: '`Portero` tiene que aceptar cualquier clase que cumpla la interfaz.', width: 13 },
  value: { accept: ['saludo'], why: 'Guarda en el atributo lo que acaba de llegar por el parámetro.', width: 8 },
}
</script>

<template>
  <RBlock id="intro" title="Práctica" layout="center">
    <div class="text-center">
      <JavaLogo class="mx-auto mb-5 !size-16" />
      <h1>Práctica</h1>
      <p>Siete ejercicios. Cada uno abre el siguiente.</p>
    </div>
  </RBlock>

  <RBlock id="relate" title="Relaciona" layout="ex" gate="e1" :total="5" heading="Relaciona" kind="Cada pieza con lo que es" :icon="Link2" color="violet">
    <RelateExercise :pairs="pairs" />
  </RBlock>

  <RBlock id="who" title="¿Clase, objeto o interfaz?" layout="ex" gate="e2" :total="5" heading="¿Clase, objeto o interfaz?" kind="De qué se habla en cada frase" :icon="Shapes" color="cyan">
    <SortExercise :items="who" :choices="kinds" />
  </RBlock>

  <RBlock id="output" title="¿Qué escribe?" layout="ex" gate="e3" :total="2" heading="¿Qué escribe?" kind="Sigue los datos de cada objeto" :icon="Search" color="blue">
    <PredictExercise :rounds="outputs" />
  </RBlock>

  <RBlock id="compiles" title="Haz de compilador" layout="ex" gate="e4" :total="5" heading="Haz de compilador" kind="¿Pasa o no pasa?" :icon="FileCheck" color="pink">
    <PredictExercise :rounds="compiles" />
  </RBlock>

  <RBlock id="blocks" title="Móntalo con piezas" layout="ex" gate="e5" :total="3" heading="Móntalo con piezas" kind="Sobran algunas" :icon="Blocks" color="green">
    <BlocksExercise :rounds="blocks" />
  </RBlock>

  <RBlock id="book" title="Escribe una clase" layout="ex" gate="e6" :total="4" heading="Escribe una clase" kind="Un libro con título, páginas y los minutos que lleva leerlo" :icon="Keyboard" color="amber">
    <GapsExercise :code="book" :gaps="bookGaps" title="Libro.java" />
  </RBlock>

  <RBlock id="greet" title="Una dependencia" layout="ex" gate="e7" :total="5" heading="Una dependencia" kind="Un portero que saluda con la pieza que le den" :icon="Plug" color="violet">
    <GapsExercise :code="greet" :gaps="greetGaps" />
  </RBlock>

  <RBlock id="done" title="Práctica completada" layout="center">
    <div class="text-center">
      <span class="rt-tile rt-green rt-ink mx-auto"><Flag aria-hidden="true" /></span>
      <h2>Práctica completada</h2>
      <p>Ya puedes leer el código de una aplicación Spring Boot sin tropezar con Java.</p>
    </div>
    <RNext />
  </RBlock>
</template>
