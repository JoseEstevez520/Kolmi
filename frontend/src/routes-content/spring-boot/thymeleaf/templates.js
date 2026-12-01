// The templates the lesson works with, as data for engine.js: the shop's offer page and the
// header that every page shares. Both the figures and the exercises draw from here.
export const TITULO = { tag: 'h1', text: 'producto', sample: 'Producto' }
export const PRECIO = { tag: 'p', text: 'precio', sample: '0' }
export const AVISO = { tag: 'p', if: 'enOferta', body: '¡En oferta!' }
export const SIN_AVISO = { tag: 'p', unless: 'enOferta', body: 'Precio normal' }
export const LISTA = { tag: 'ul', children: [{ tag: 'li', each: ['parecido', 'parecidos'], text: 'parecido', sample: 'Otro' }] }
export const ENLACE = { tag: 'a', href: '/contacto', body: 'Contacto' }
export const OFERTA = [TITULO, PRECIO, AVISO, LISTA, ENLACE]

// What `/oferta` puts in the Model.
export const OFERTA_MODEL = { producto: 'Teclado', precio: 49, enOferta: true, parecidos: ['Ratón', 'Pantalla'] }

// A header kept apart (`fragmentos.html`), to be inserted in each page. A th:replace brings the
// fragment's own tag along, so the header is the element that lands in the page.
export const CABECERA = [{ tag: 'a', href: '/oferta', body: 'Oferta' }]
export const FRAGMENTOS = { 'fragmentos :: cabecera': [{ tag: 'header', children: CABECERA }] }
