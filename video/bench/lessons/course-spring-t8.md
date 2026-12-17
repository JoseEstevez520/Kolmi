# La ruta y el controlador

Quién atiende cada dirección, y qué se contesta.

## El controlador

Una clase controlador es la que atiende las peticiones. Se marca con `@RestController`.

Y es un bean como los de la lección anterior: Spring crea un objeto de ella y lo guarda en el contenedor.

Cada método con `@GetMapping` es una ruta que ese bean atiende. Spring las apunta todas en su mapa.

Un método puede atender varias rutas: `@GetMapping({"/", "/inicio"})`.

Llega una petición: Spring mira su ruta en el mapa, llama al método de ese bean y envía en la respuesta lo que devuelve.

```
@RestController
public class Tienda {

    @GetMapping("/oferta")
    String oferta() {
        return "Oferta";
    }

    @GetMapping("/saludo")
    String saludo() {
        return "Hola";
    }
}
```

## La ruta tiene que coincidir

La ruta de la petición tiene que ser exactamente una de las del mapa.

`/Oferta` no es `/oferta`: las mayúsculas cuentan. Respuesta: `404`.

Tampoco es la misma `/oferta/`, con la barra del final. Otro `404`.

Y la petición tiene un método, como `GET` o `POST`. `@GetMapping` solo atiende `GET`: con `POST` la ruta existe pero no para eso, y Spring responde `405`.

Si dos métodos atienden la misma ruta completa y el mismo método HTTP, sin ninguna condición que los distinga, Spring no sabe a cuál llamar: avisa y la aplicación no arranca.

## ¿Qué responde?

Mira la ruta y el método.

1. Un método con `@GetMapping("/oferta")`. Llega `GET /oferta/`, con una barra al final. ¿Qué responde?

Opciones: `404` · `200`: la barra no importa · `405`

2. El mismo método. Llega `POST /oferta`.

Opciones: `404`: esa ruta no existe · `200`: la ruta es la misma · `405`

## Un principio común

Si todas las rutas de una clase empiezan igual, lo escribes una vez por método.

`@RequestMapping` en la clase pone el principio de todas sus rutas.

La ruta completa es el principio más la del método. Aquí hay dos.

Sin ese principio, `/oferta` ya no existe: la ruta del método es solo la mitad.

```
@RestController
public class Tienda {

    @GetMapping("/tienda/oferta")
    String oferta() { … }

    @GetMapping("/tienda/saludo")
    String saludo() { … }
}
```

```
@RestController
@RequestMapping("/tienda")
public class Tienda {

    @GetMapping("/oferta")
    String oferta() { … }

    @GetMapping("/saludo")
    String saludo() { … }
}
```

## Qué se contesta

Con `@RestController`, lo que devuelve el método es el contenido de la respuesta, con un `200`. Aquí, el texto `Hola`.

Con `@Controller` es distinto: lo que devuelve es el nombre de una vista, una página de la carpeta `templates/`.

`return "inicio"` envía la página `templates/inicio.html`. (Las páginas se sirven con el starter de Thymeleaf, y rellenarlas con datos es el siguiente tema.)

Si esa página no existe, no hay nada que enviar y Spring responde `500`: el código de «algo ha fallado dentro del servidor».

```
@RestController
public class Textos {

    @GetMapping("/hola")
    String hola() {
        return "Hola";
    }
}
```

```
@Controller
public class Paginas {

    @GetMapping("/inicio")
    String pagina() {
        return "inicio";
    }
}
```

```
@Controller
public class Paginas {

    @GetMapping("/inicio")
    String pagina() {
        return "otra";
    }
}
```

## Pruébalo

Cambia la marca de la clase y lo que devuelve. Existe una página `templates/inicio.html`.

El texto, tal cual, con 200

## Comprueba la idea

Una sola respuesta es la buena.

Una clase lleva `@RequestMapping("/tienda")` y un método `@GetMapping("/oferta")`. ¿Qué ruta atiende ese método?

- `/tienda/oferta`
- `/oferta`
- `/tienda`
- Las dos, `/tienda` y `/oferta`

## Lo que te llevas

Un controlador es un bean con métodos marcados con `@GetMapping`: cada uno atiende una ruta.

La ruta tiene que coincidir exactamente, y el método también: si no, `404` o `405`. El nombre del método no cuenta.

`@RequestMapping` en la clase pone el principio de todas sus rutas.

Con `@RestController`, lo que devuelve el método es la respuesta. Con `@Controller`, el nombre de una vista.
