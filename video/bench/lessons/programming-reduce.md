# reduce: reducir un array a un valor

`reduce` recorre un array y lo convierte en un único valor: una suma, un total, un objeto.

## Cómo funciona

```js
const precios = [4, 9, 12];
const total = precios.reduce((acumulado, precio) => acumulado + precio, 0);
// total vale 25
```

- El segundo argumento, `0`, es el valor inicial del acumulado.
- En cada vuelta, la función recibe el acumulado y el elemento actual, y devuelve el nuevo acumulado.
- Vuelta 1: 0 + 4 = 4. Vuelta 2: 4 + 9 = 13. Vuelta 3: 13 + 12 = 25.

## Errores típicos

- Olvidar el valor inicial: con un array vacío, `reduce` da un error.
- Olvidar devolver el acumulado dentro de la función.

## Cuándo usarlo

Cuando necesitas un solo resultado a partir de muchos elementos: sumar, contar, agrupar. Si solo quieres transformar cada elemento, usa `map`.
