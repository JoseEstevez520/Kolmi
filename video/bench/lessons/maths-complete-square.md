# Completar el cuadrado

Completar el cuadrado es una técnica para reescribir un polinomio de segundo grado de forma que su mínimo (o su máximo) se lea directamente.

## La idea

Queremos pasar de `x² + 6x + 5` a una forma con un cuadrado: `(x + 3)² − 4`. En la segunda forma se ve enseguida que el mínimo vale `−4`, cuando `x = −3`.

## Los pasos

1. Toma el coeficiente de `x` (el `6`) y divídelo entre dos: `3`.
2. Elévalo al cuadrado: `3² = 9`.
3. Suma y resta ese `9` para no cambiar nada: `x² + 6x + 9 − 9 + 5`.
4. Los tres primeros términos forman un cuadrado perfecto: `(x + 3)²`.
5. Junta el resto: `−9 + 5 = −4`.

El resultado es `x² + 6x + 5 = (x + 3)² − 4`.

## Por qué funciona

El vértice de la parábola `y = (x + 3)² − 4` está en `(−3, −4)`: la parte `(x + 3)²` nunca es negativa, así que el valor más pequeño se alcanza cuando es cero.

## Para recordar

- El número que se suma y se resta es siempre `(coeficiente de x / 2)²`.
- La forma final `(x + h)² + k` da el vértice `(−h, k)` de un vistazo.
