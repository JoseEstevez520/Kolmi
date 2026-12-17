// Piezas visuales. Cada escena es una lista de primitivas con clave: la misma clave se desplaza, el resto aparece o se va.
export const box = (k, x, y, w, h, t = "", c = "box") => ({ k, x, y, w, h, t, c });
export const txt = (k, x, y, t, c = "", w = 780) => ({ k, x, y, w, h: 56, t, c: "text " + c });
export const line = (k, x1, y1, x2, y2, c = "") => ({ k, l: [x1, y1, x2, y2], c });
const X = 1085;
// Celdas en fila (array o string). cls: {indice: "hi"}
export const cells = (k, arr, { x = X, y = 300, w = 90, h = 90, gap = 8, idx = true, cls = {}, keys } = {}) =>
  arr.flatMap((v, i) => {
    const id = k + (keys ? keys[i] : i), px = x + i * (w + gap);
    return [box(id, px, y, w, h, v, "box mono center " + (cls[i] || "")),
      ...(idx ? [box(id + "i", px, y + h + 4, w, 40, String(i), "text muted center small")] : [])];
  });
// Salida de consola
export const out = (lines, { y = 640, x = X, k = "out" } = {}) =>
  lines.map((l, i) => box(k + i, x, y + i * 70, 780, 60, l, "text mono out"));
// Variables: [nombre, valor, clase]
export const vars = (list, { x = X, y = 240, k = "var", nw = 240, vw = 540, gap = 92 } = {}) =>
  list.flatMap(([n, v, c], i) => [box(k + n + "n", x, y + i * gap, nw, 68, n, "text mono right muted"),
    box(k + n + "v", x + nw + 16, y + i * gap, vw, 68, v, "box mono " + (c || ""))]);
// Tabla clave/valor
export const table = (k, title, rows, { x = X, y = 250, kw = 250, vw = 530 } = {}) => [
  txt(k + "t", x, y - 66, title, "muted", kw + vw),
  ...rows.flatMap(([a, b, c], i) => [box(k + a + "k", x, y + i * 76, kw, 66, a, "box mono " + (c || "")),
    box(k + a + "v", x + kw + 8, y + i * 76, vw, 66, b, "box mono " + (c || ""))]),
];
// Árbol: {id: [etiqueta, cx, y, padre, clase]}
export const tree = (nodes, { k = "n", w = 190, h = 72 } = {}) => Object.entries(nodes).flatMap(([id, [t, cx, y, p, c]]) => [
  box(k + id, cx - w / 2, y, w, h, t, "pill mono center " + (c || "")),
  ...(p && nodes[p] ? [line(k + "l" + id, nodes[p][1], nodes[p][2] + h, cx, y)] : []),
]);
// Ventana de navegador con barra
export const win = (k, x, y, w, h, title = "") => [box(k, x, y, w, h, "", "win"),
  box(k + "d", x + 22, y + 18, 90, 16, "<i></i><i></i><i></i>", "dots"),
  box(k + "u", x + 130, y + 8, w - 150, 40, title, "text mono small muted")];
// Elementos de una página: [clave, texto, clase]
export const items = (list, { x = X + 40, y = 250, w = 700, h = 62, gap = 76, k = "it" } = {}) =>
  list.map(([id, t, c], i) => box(k + id, x, y + i * gap, w, h, t, "item " + (c || "")));
