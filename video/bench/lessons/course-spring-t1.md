# ¿Qué es Java?

El lenguaje en el que vas a escribir todo el curso. Antes de usarlo, qué problema resuelve.

## Un programa

Un programa es una lista de instrucciones. El ordenador las cumple una a una, de arriba abajo.

Quien las cumple es el procesador. Y solo entiende sus propias instrucciones, que son números.

Escribir así sería insufrible. Por eso se usa un lenguaje de programación: texto con palabras y reglas fijas que una persona puede leer. Java es uno.

Pero el procesador sigue sin entender ese texto. Alguien tiene que traducirlo.

## Por qué Java traduce dos veces

Una forma es traducir tu texto a los números de un ordenador concreto. Eso es compilar, y lo hace un programa: el compilador.

El problema: esa traducción solo sirve ahí. Con otro sistema operativo (el programa base del ordenador: Windows, Linux, macOS) hay que hacer otra.

Java hace otra cosa. Compila una sola vez a un lenguaje intermedio que el procesador no entiende por sí solo: el bytecode.

Y cada ordenador tiene un programa que sí lo entiende y lo ejecuta allí: la máquina virtual de Java, o JVM. Hay una para cada sistema.

Resultado: escribes y compilas una vez, y el mismo bytecode funciona en cualquier ordenador que tenga su JVM. Para eso existe Java así.

## De tu fichero a la pantalla

Tu texto se guarda en un fichero terminado en `.java`. Es el código fuente.

En la terminal (la ventana donde se escriben órdenes) lo compilas con `javac Hola.java`. `javac` es el compilador de Java.

Si el texto está bien, aparece `Hola.class`: dentro va el bytecode.

Con `java Hola` arrancas la JVM y le pides que ejecute ese bytecode.

El programa hace lo suyo. Este escribe `Hola` en la pantalla.

## Tu primer programa

Esto es un programa entero. Vamos línea a línea; hoy no hace falta entender todas las palabras.

En Java el código va dentro de una clase, aquí `Hola`, y el fichero se llama igual: `Hola.java`. Qué es una clase por dentro tiene su propio tema.

`main` es el punto de entrada: la JVM empieza a ejecutar por aquí. En este ejemplo lo escribimos así. Java distingue mayúsculas: `Main` no es `main`.

`System.out.println` escribe una línea en la pantalla: entre los paréntesis va el texto, entre comillas, y sale tal cual. El `;` cierra la instrucción.

Las instrucciones se ejecutan en orden: primero la de arriba y después la siguiente.

Las llaves `{ }` marcan dónde empieza y dónde acaba cada parte. Cada una que se abre, se cierra.

```
public class Hola {
    public static void main(String[] args) {
        System.out.println("Hola");
        System.out.println("Esto es Java");
    }
}
```

## Si escribes algo mal

El compilador revisa tu texto antes de nada. Si algo no cumple las reglas, te dice el fichero y la línea, y no crea el `.class`. Es un error de compilación.

Aquí dice que en la línea 3 esperaba un `;`.

## Lo que instalas: el JDK

Para programar en Java instalas el JDK (Java Development Kit). Viene por versiones numeradas, como Java 25.

Una biblioteca es código que alguien ya escribió y que tu programa puede usar.

## Comprueba la idea

Una sola respuesta es la buena.

Escribes un programa en Java y se lo das tal cual al procesador. ¿Por qué no lo entiende?

- Porque el procesador solo entiende sus propias instrucciones, que son números, y no el texto de un lenguaje
- Porque el texto de Java es demasiado largo para él
- Porque el procesador solo puede cumplir una instrucción
- Porque Java no se puede usar con ningún sistema operativo

## Lo que te llevas

Java es un lenguaje de programación: un texto con reglas que escribes tú.

`javac` lo compila a bytecode, en un fichero `.class`.

La JVM de cada ordenador ejecuta ese bytecode. Por eso el mismo programa vale para todos.
