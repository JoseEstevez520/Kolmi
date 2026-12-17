import { box, txt, line, tree, win, items, vars, out } from "./lib.mjs";
const pag = (list, t = "lista.html") => [...win("w", 1085, 150, 780, 500, t), ...items(list, { x: 1125, y: 240 })];
const pan = ["pan", "Pan"], leche = ["leche", "Leche"], hue = ["hue", "Huevos"], cafe = ["cafe", "Café"];
const suelto = (t) => box("ithue", 1300, 720, 300, 62, t, "item ghost center");
const C = ["const li = document.createElement(\"li\");", "li.textContent = \"Huevos\";", "lista.append(li);"];
const P = ["lista.prepend(li);      // al principio", "lista.append(li);       // al final", "pan.after(li);          // justo después", "leche.before(li);       // justo antes"];
const Q = ["leche.remove();", "pan.replaceWith(cafe);", "lista.innerHTML = \"\";   // vaciar"];
const K = ["li.classList.add(\"hecho\");", "li.classList.remove(\"hecho\");", "li.classList.toggle(\"hecho\");", "li.classList.contains(\"hecho\");"];
const A = ["li.setAttribute(\"title\", \"barato\");", "li.dataset.id = \"3\";  // data-id=\"3\"", "const copia = li.cloneNode(true);", "lista.append(copia);"];
const T = ["// nombre lo escribe el usuario", "const nombre = \"<img onerror=...>\";", "", "li.innerHTML = nombre;    // peligro", "li.textContent = nombre;  // bien"];
const B = ["datos.forEach((d) => {", "  const li = document.createElement(\"li\");", "  li.textContent = d;", "  lista.append(li);", "});"];
export default { title: "Crear y colgar", beats: [
  { say: "Añadir algo a la página son tres pasos.", code: C, v: pag([pan, leche]) },
  { say: "Primero, createElement fabrica el elemento. Todavía está suelto, no se ve.", hl: [0], v: [...pag([pan, leche]), suelto("li")] },
  { say: "Segundo, lo rellenas con textContent.", hl: [1], v: [...pag([pan, leche]), suelto("Huevos")] },
  { say: "Tercero, lo cuelgas con append. Ahora sí aparece.", hl: [2], v: pag([pan, leche, [hue[0], hue[1], "hi"]]) },
  { say: "Puedes elegir dónde colocarlo. prepend, al principio.", title: "Dónde ponerlo", code: P, hl: [0], v: pag([[hue[0], hue[1], "hi"], pan, leche]) },
  { say: "append, al final.", hl: [1], v: pag([pan, leche, [hue[0], hue[1], "hi"]]) },
  { say: "after, justo después de otro.", hl: [2], v: pag([pan, [hue[0], hue[1], "hi"], leche]) },
  { say: "Y before, justo antes.", hl: [3], v: pag([pan, [hue[0], hue[1], "hi"], leche]) },
  { say: "Fíjate: es siempre el mismo elemento. No se copia, se mueve.", v: pag([[hue[0], hue[1], "solid"], pan, leche]), pause: 1 },
  { say: "Para quitar, remove.", title: "Quitar y sustituir", code: Q, hl: [0], v: pag([hue, pan, [leche[0], leche[1], "bad"]]) },
  { say: "Desaparece de la lista.", hl: [0], v: pag([hue, pan]) },
  { say: "replaceWith cambia uno por otro.", hl: [1], v: pag([hue, [cafe[0], cafe[1], "hi"]]) },
  { say: "Y poner innerHTML vacío borra todo lo de dentro. Úsalo antes de volver a pintar.", hl: [2], v: pag([]) },
  { say: "Para el aspecto, cambia clases. add la pone.", title: "Clases", code: K, hl: [0], v: pag([pan, [leche[0], leche[1], "strike"]]) },
  { say: "remove la quita.", hl: [1], v: pag([pan, leche]) },
  { say: "toggle la alterna: si no está la pone, y si está la quita.", hl: [2], v: pag([pan, [leche[0], leche[1], "strike"]]) },
  { say: "contains solo pregunta, y da true o false.", hl: [3], v: [...pag([pan, [leche[0], leche[1], "strike"]]), ...out(["true"], { y: 720, x: 1085 })] },
  { say: "Los atributos se ponen con setAttribute.", title: "Atributos y copias", code: A, hl: [0], v: pag([[hue[0], hue[1], "hi"]]) },
  { say: "Y los data, con dataset.", hl: [1], v: [...pag([[hue[0], hue[1], "hi"]]), ...vars([["data-id", "\"3\""]], { y: 720 })] },
  { say: "Si quieres una copia de verdad, cloneNode con true copia también lo de dentro.", hl: [2, 3], v: pag([hue, ["copia", "Huevos", "hi"]]) },
  { say: "Cuidado con el texto que escribe el usuario.", title: "textContent o innerHTML", code: T, hl: [1], v: pag([["u", "?"]]) },
  { say: "innerHTML lo interpreta como HTML, y puede colar código.", hl: [3], v: pag([["u", "&#128444; código ejecutado", "bad"]]) },
  { say: "textContent lo enseña tal cual. Con datos, usa siempre este.", hl: [4], v: pag([["u", "&lt;img onerror=...&gt;", "ok"]]), pause: 1 },
  { say: "El patrón que vas a escribir en el examen: recorrer los datos.", title: "El patrón de pintar una lista", code: B, hl: [0], v: pag([]) },
  { say: "Por cada uno, crear.", hl: [1], v: pag([]) },
  { say: "Rellenar.", hl: [2], v: pag([]) },
  { say: "Y colgar. Uno.", hl: [3], v: pag([pan]) },
  { say: "Otro.", hl: [3], v: pag([pan, leche]) },
  { say: "Y otro.", hl: [3], v: pag([pan, leche, hue]), pause: 1.5 },
] };
