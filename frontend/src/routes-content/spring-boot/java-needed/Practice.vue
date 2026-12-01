<script setup>
import { Box, FileCheck, Flag, Hammer, Link2, List, PencilRuler, Plug, Search, Shapes, SquarePen, Zap } from '@lucide/vue'
import RBlock from '../../../components/routes/RBlock.vue'
import RNext from '../../../components/routes/RNext.vue'
import RelateExercise from '../../../components/routes/RelateExercise.vue'
import SortExercise from '../../../components/routes/SortExercise.vue'
import PredictExercise from '../../../components/routes/PredictExercise.vue'
import OrderExercise from '../../../components/routes/OrderExercise.vue'
import { JavaLogo } from '../../../components/routes/logos.js'
import DesignExercise from './DesignExercise.vue'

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

const piece = (kind, code, ok, why, miss) => ({ kind, code, ok, why, miss })
const design = [
  {
    ask: 'Elige las clases y las interfaces que hacen falta.',
    statement: 'Una tienda guarda productos, cada uno con su nombre y su precio. Al terminar una compra avisa al cliente, por correo o por SMS, y tiene que poder cambiar de uno a otro sin tocar el código de quien avisa.',
    why: 'Una clase para los datos del producto, una interfaz con lo que tienen en común el correo y el SMS, una clase por cada forma, y un `Avisador` que pide un `Mensajero` en vez de crear el suyo.',
    pieces: [
      piece('Clase', 'public class Producto {\n    String nombre;\n    int precio;\n}', true, 'Cada producto tiene sus datos, y de una clase se crean tantos objetos como hagan falta.', 'Los productos tienen datos propios, y eso es lo que describe una clase.'),
      piece('Interfaz', 'public interface Mensajero {\n    void enviar(String texto);\n}', true, 'Dice qué hay que saber hacer, enviar, sin escribir cómo: así valen las dos formas.', 'Falta lo que el correo y el SMS tienen en común: una interfaz que diga que los dos saben enviar.'),
      piece('Clase', 'public class Correo implements Mensajero {\n    public void enviar(String texto) { … }\n}', true, 'Es la forma de avisar por correo.', 'El enunciado pide avisar por correo: hace falta la clase que lo hace.'),
      piece('Clase', 'public class Sms implements Mensajero {\n    public void enviar(String texto) { … }\n}', true, 'Es la forma de avisar por SMS.', 'El enunciado pide avisar por SMS: hace falta la clase que lo hace.'),
      piece('Clase', 'public class Avisador {\n    public Avisador(Mensajero mensajero) { … }\n}', true, 'Pide un `Mensajero`, sea el que sea: así no hay que tocarlo para pasar de correo a SMS.', 'Falta quien avisa, y que pida un `Mensajero` para no depender de uno solo.'),
      piece('Clase', 'public class Avisador {\n    private Correo correo = new Correo();\n}', false, 'Con `new Correo()` dentro, `Avisador` queda atado al correo: para avisar por SMS habría que cambiar su código.'),
      piece('Clase', 'public class Mensajero {\n    public void enviar(String texto) { … }\n}', false, 'Una clase trae el código ya escrito, solo uno: no deja elegir entre correo y SMS.'),
      piece('Interfaz', 'public interface Producto {\n    int precioDe(int unidades);\n}', false, 'Un producto tiene datos, y de una interfaz no se puede hacer `new` para crear uno.'),
      piece('Clase', 'public class Descuento {\n    int porcentaje;\n}', false, 'El enunciado no habla de ningún descuento: sobra.'),
    ],
  },
  {
    ask: 'Ahora, lo que lleva dentro la clase `Producto`.',
    statement: 'Un producto tiene nombre y precio, y no puede existir sin los dos. Y hay que poder preguntarle cuánto cuestan varias unidades: el método entrega ese número.',
    wrap: ['public class Producto {', '}'],
    why: 'Los dos atributos, un constructor que pide los dos para que el producto nazca completo, y un método que recibe las unidades y entrega el total.',
    pieces: [
      piece('Atributos', 'String nombre;\nint precio;', true, 'Son los datos que tiene cada producto.', 'Faltan los datos del producto: su nombre y su precio.'),
      piece('Constructor', 'public Producto(String nombre, int precio) {\n    this.nombre = nombre;\n    this.precio = precio;\n}', true, 'Pide los dos datos en el `new` y deja el producto listo al nacer.', 'Falta lo que obliga a dar nombre y precio al crear el producto: un constructor con los dos.'),
      piece('Método', 'int precioDe(int unidades) {\n    return precio * unidades;\n}', true, 'Recibe las unidades como parámetro y entrega un número, con `return`.', 'Falta el método que, con unas unidades, entrega lo que cuestan.'),
      piece('Constructor', 'public Producto() { }', false, 'Con un constructor vacío se podría hacer `new Producto()` y el producto nacería sin nombre ni precio, justo lo que no puede pasar.'),
      piece('Constructor', 'public Producto(String nombre) {\n    this.nombre = nombre;\n}', false, 'No pide el precio: el producto podría nacer con el precio a `0`.'),
      piece('Método', 'void precioDe(int unidades) {\n    System.out.println(precio * unidades);\n}', false, 'Con `void` no entrega nada: quien lo llama no recibe el número, solo se escribe en la pantalla.'),
      piece('Atributos', 'int unidades;', false, 'Las unidades no son de cada producto: le llegan al método como parámetro.'),
    ],
  },
  {
    ask: 'Y en `main`, ¿qué líneas montan el aviso?',
    statement: 'Ya están escritos `Mensajero`, `Correo`, `Sms` y `Avisador`, que tiene un método `avisar(String texto)`. Hay que avisar por SMS de «Compra hecha».',
    wrap: ['public static void main(String[] args) {', '}'],
    join: '\n',
    why: 'Se crea el `Sms`, se le pasa al `Avisador` que lo necesita, y se llama a `avisar` con el texto.',
    pieces: [
      piece('Línea', 'Sms sms = new Sms();', true, 'Hace falta el objeto que envía por SMS.', 'Falta crear el objeto que envía por SMS.'),
      piece('Línea', 'Avisador avisador = new Avisador(sms);', true, 'Se le pasa lo que pide su constructor, un `Mensajero`: el `sms`.', 'Falta crear el `Avisador` y pasarle el `sms`.'),
      piece('Línea', 'avisador.avisar("Compra hecha");', true, 'Es la llamada que hace el aviso, con el texto que pide.', 'Falta la llamada que de verdad avisa.'),
      piece('Línea', 'Avisador avisador = new Avisador();', false, '`Avisador` solo tiene un constructor, y pide un `Mensajero`: sin él no compila.'),
      piece('Línea', 'Mensajero mensajero = new Mensajero();', false, '`Mensajero` es una interfaz: no tiene código y no se puede hacer `new` de ella.'),
      piece('Línea', 'Correo correo = new Correo();', false, 'Se pide avisar por SMS: el `Correo` sobra.'),
      piece('Línea', 'avisador.avisar();', false, '`avisar` pide un texto, y aquí no se le da ninguno: no compila.'),
    ],
  },
]

const startUp = [
  { text: '`new` crea el objeto, con sus atributos todavía sin valor', color: 'violet', icon: Box, why: 'Lo primero que pasa al escribir `new` es que nace el objeto, vacío.' },
  { text: 'Se ejecuta el constructor, con `"Taza"` y `4`', color: 'pink', icon: Hammer, why: 'El constructor se ejecuta justo al hacer `new`, cuando el objeto ya existe.' },
  { text: '`this.nombre = nombre` guarda `"Taza"` en el objeto', color: 'amber', icon: SquarePen, why: 'Las líneas del constructor se cumplen de arriba abajo, y esta va primero.' },
  { text: '`this.precio = precio` guarda `4` en el objeto', color: 'cyan', icon: SquarePen, why: 'Es la segunda línea del constructor.' },
  { text: 'La variable `taza` se refiere al objeto, ya listo', color: 'green', icon: Link2, why: 'La variable recibe el objeto cuando el `new` ha terminado.' },
]

const swap = [
  {
    ask: '`Avisador` crea su `Correo` con `new` dentro. Quieres que avise por SMS. ¿Qué hace falta?',
    options: [
      { text: 'Tocar el código de `Avisador`, porque está atado a `Correo`', ok: true, why: 'Al crearlo él mismo, para cambiar de pieza hay que cambiar su código.' },
      { text: 'Nada: `Avisador` ya se adapta solo', ok: false, why: 'Mientras escriba `new Correo()`, solo sabe usar un `Correo`.' },
      { text: 'Solo escribir la clase `Sms`', ok: false, why: 'Tener la clase no cambia lo que `Avisador` crea.' },
    ],
  },
  {
    ask: '`Avisador` ahora pide un `Mensajero` en su constructor. ¿Qué tiene que cumplir `Sms` para que se lo pasen?',
    options: [
      { text: 'Implementar `Mensajero`, con su método `enviar`', ok: true, why: 'Donde se pide un `Mensajero` vale cualquier objeto cuya clase lo implemente.' },
      { text: 'Llamarse `Correo`', ok: false, why: 'El nombre no cuenta: lo que cuenta es el compromiso con la interfaz.' },
      { text: 'Estar escrita dentro de `Avisador`', ok: false, why: 'Cada clase va en lo suyo. `Avisador` solo pide un `Mensajero`.' },
    ],
  },
  {
    ask: 'Con `Mensajero` ya puesto, pasas de usar `Correo` a usar `Sms`. ¿Cuánto cambia el código de `Avisador`?',
    options: [
      { text: 'Nada: quien lo crea le pasa otra pieza', ok: true, why: '`Avisador` solo depende de la interfaz. Quién la cumple se decide fuera.' },
      { text: 'Su constructor entero', ok: false, why: 'Sigue pidiendo un `Mensajero`, igual que antes.' },
      { text: 'Hay que escribir otro `Avisador` para cada clase', ok: false, why: 'Con la interfaz basta uno solo.' },
    ],
  },
]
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

  <RBlock id="design" title="Decide qué hace falta" layout="ex" gate="e5" :total="3" heading="Decide qué hace falta" kind="Un enunciado y las piezas posibles" :icon="PencilRuler" color="green">
    <DesignExercise :rounds="design" />
  </RBlock>

  <RBlock id="start" title="Qué pasa al hacer new" layout="ex" gate="e6" :total="1" heading="Qué pasa al hacer new" kind="Ordena lo que ocurre con `new Producto(&quot;Taza&quot;, 4)`" :icon="List" color="amber">
    <OrderExercise :steps="startUp" explanation="El objeto nace, se ejecuta el constructor línea a línea y la variable se refiere al resultado." />
  </RBlock>

  <RBlock id="swap" title="Cambia la pieza" layout="ex" gate="e7" :total="3" heading="Cambia la pieza" kind="Quién depende de quién" :icon="Plug" color="violet">
    <PredictExercise :rounds="swap" />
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
