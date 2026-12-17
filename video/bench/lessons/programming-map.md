# Transformar un array con map

El método `map` convierte cada elemento de un array en otro, aplicándole una función. Devuelve un array nuevo: el original no cambia.

## Cómo funciona

`map` recorre el array, llama a la función con cada elemento y guarda el resultado en el mismo lugar. La función recibe el valor (y, si hace falta, el índice). El array de salida tiene exactamente la misma longitud que el de entrada.

## Un ejemplo

Partimos de los números `[1, 2, 3]`. Queremos el doble de cada uno. La función es `x => x * 2`.

```js
const dobles = [1, 2, 3].map(x => x * 2);
// dobles es [2, 4, 6]
```

El `1` se convierte en `2`, el `2` en `4` y el `3` en `6`. El array original `[1, 2, 3]` sigue intacto.

## Cuándo usarlo

`map` sirve cuando quieres transformar todos los elementos de la misma manera: pasar nombres a mayúsculas, quedarte con un campo de cada objeto, o pasar euros a otra moneda. Si solo quieres conservar algunos elementos, usa `filter`; si quieres un único resultado, usa `reduce`.

## Para recordar

- `map` siempre devuelve un array nuevo, con un resultado por elemento.
- No modifica el array original.
- Si la transformación no se aplica a todos los elementos, `map` no es la herramienta.
