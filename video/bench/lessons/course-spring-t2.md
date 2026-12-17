# Qué hace una aplicación web

Lo que pasa desde que escribes una dirección hasta que ves la página.

## Uno pide y otro responde

Abres una página en el navegador: el programa para ver webs, como Chrome o Firefox.

La página no está en tu navegador. La tiene otro programa, siempre en marcha y esperando: el servidor. (También se llama así al ordenador donde está en marcha.)

El navegador le envía un mensaje diciendo qué quiere. Es la petición.

El servidor contesta con otro mensaje, la respuesta. El navegador la dibuja y ves la página.

Y vuelve a esperar. Una aplicación web es eso: un programa que espera peticiones y contesta a cada una, vengan de quien vengan.

## La dirección, por partes

Lo que escribes en la barra del navegador es una dirección, o URL. Cada parte dice una cosa.

`http` es HTTP: las reglas que siguen el navegador y el servidor para escribirse esos mensajes.

Esta parte dice a qué ordenador va. `localhost` significa «este mismo ordenador»: el tuyo, donde probarás tus aplicaciones.

En un ordenador puede haber varios programas esperando. El puerto es el número que dice a cuál va la petición.

La ruta es lo que le pides a ese programa. Si no escribes ninguna, la ruta es `/`.

En muchas webs no ves el puerto: si es el habitual (80 con `http`, 443 con `https`) no se escribe. `https` es HTTP con los mensajes protegidos.

## Lo que de verdad se envía

Esos mensajes son texto. Así es, recortada, la petición que sale al abrir `http://localhost:8080/saludo`.

`GET` es el método: qué quieres hacer. `GET` significa «dame esto», y es lo que usa el navegador cuando escribes una dirección. Después va la ruta.

La respuesta empieza por un número que dice cómo ha ido: el código de estado. `200` es «todo bien».

Después va el contenido, y una línea que dice de qué clase es. Aquí es HTML, el lenguaje de las páginas: texto con etiquetas. `<h1>` marca un título.

El navegador lee ese HTML y lo dibuja. Tú ves un título que dice «Hola», no las etiquetas.

```
GET /saludo HTTP/1.1
Host: localhost:8080
```

```
HTTP/1.1 200
Content-Type: text/html

<h1>Hola</h1>
```

## Dentro de la aplicación

Dentro, tu aplicación tiene código preparado para unas rutas concretas. Esta tiene tres: `/`, `/saludo` y `/hora`.

Llega una petición. La aplicación mira su ruta y busca el código que le toca.

Lo ejecuta, y lo que sale viaja en la respuesta, con un `200`.

Si piden una ruta que nadie atiende, la aplicación contesta igual, pero con un `404`: no encontrado.

Otra cosa muy distinta: si en ese puerto no hay ningún programa esperando, no llega ninguna respuesta, ni siquiera un código de estado. El navegador solo puede decir que no se conecta.

## Una respuesta que cambia

La respuesta no tiene por qué estar escrita de antemano: la aplicación ejecuta código en cada petición. Pruébalo.

## Comprueba la idea

Una sola respuesta es la buena.

Abres `http://localhost:8080/precios` y ves un `404`. ¿Qué ha pasado?

- No hay ningún programa esperando en el puerto `8080`
- El servidor responde que no encuentra lo que se ha pedido
- El navegador no ha llegado a enviar la petición
- Todo ha ido bien y la página está vacía

## Lo que te llevas

El navegador envía una petición y el servidor devuelve una respuesta.

La dirección dice el ordenador, el puerto (a qué programa) y la ruta (qué le pides).

La aplicación elige por la ruta qué código ejecutar. La respuesta lleva un código, como `200` o `404`, y un contenido.
