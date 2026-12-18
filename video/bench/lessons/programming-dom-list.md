# Pintar una lista en el DOM desde un array

Un ejercicio clásico: tenemos los datos en un array y queremos mostrarlos como una lista en la página, solo los que cumplen una condición.

## Los datos

Un array con los platos de un menú, cada uno con su nombre y su precio:

```js
const platos = [
  { nombre: "Caldo", precio: 9 },
  { nombre: "Pulpo", precio: 12 },
  { nombre: "Flan", precio: 4 },
];
```

En la página hay una lista vacía: `<ul id="menu"></ul>`.

## Recorrer y crear elementos

Se recorre el array con `forEach`. Para cada plato se crea un elemento `li` con `document.createElement("li")`, se le pone el texto con `textContent` y se añade a la lista con `append`.

```js
const menu = document.querySelector("#menu");
platos.forEach((plato) => {
  const li = document.createElement("li");
  li.textContent = plato.nombre + " · " + plato.precio;
  menu.append(li);
});
```

Paso a paso, a cada vuelta cambia la variable `plato` y la lista crece:

- Primera vuelta: `plato` es Caldo. Se crea un `li` con "Caldo · 9" y la lista tiene 1 elemento.
- Segunda vuelta: `plato` es Pulpo. La lista tiene 2 elementos.
- Tercera vuelta: `plato` es Flan. La lista tiene 3 elementos.

Al terminar, `console.log(menu.children.length)` escribe 3.

## Solo algunos: filter

Si solo queremos los platos baratos, de menos de 10 euros, filtramos antes de recorrer:

```js
platos.filter((p) => p.precio < 10).forEach(...)
```

`filter` devuelve un array nuevo con los platos que cumplen la condición: Caldo y Flan. El Pulpo se queda fuera. El array original no cambia: `console.log(platos.length)` sigue escribiendo 3 y `console.log(baratos.length)` escribe 2.

## Para recordar

- Los datos viven en el array; la página es solo la vista.
- `createElement` crea el elemento, `textContent` le da el texto y `append` lo coloca en la página.
- `filter` elige qué se pinta sin tocar el array original.
