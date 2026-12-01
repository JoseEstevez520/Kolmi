// A goal of the template lab is a list of conditions on the page that comes out (a list of
// { tag, text?, children? }), all of which must hold. They are data, so the goals live with the
// lesson:
//   { at: 0, tag?: 'h1', text?: 'x' }       the element at that place has that tag and text
//   { none: { tag?, text? } }               no element of the page has that tag and text
//   { children: { tag: 'ul', n: 3 } }       the first element with that tag has n children
const same = (el, want) => !!el && (want.tag === undefined || el.tag === want.tag) && (want.text === undefined || el.text === want.text)

export function meets(conditions, page) {
  return conditions.every((c) => {
    if (c.at !== undefined) return same(page[c.at], c)
    if (c.none) return !page.some((e) => same(e, c.none))
    if (c.children) return page.find((e) => e.tag === c.children.tag)?.children.length === c.children.n
    return false
  })
}
