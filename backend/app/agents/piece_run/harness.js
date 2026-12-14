// Runs a piece the way the sandbox frame does, with no browser: Vue's own runtime and template
// compiler (vue.global.prod.js, loaded before this file) mount it on a renderer that keeps its
// nodes in memory. The frame's surroundings are stood in for: the step messages a scene sends,
// timers run a few rounds, and elastic-ui's parts are plain parts that render their slots (what
// they draw is the library's, already tested; what is checked here is the piece's own code).
// Errors are collected; nothing here reaches a network or a file.
var __errors = []
var __listeners = {}
var __timers = []
var __note = function (where, err) {
  var text = err && err.message ? err.message : String(err)
  // The production build names where an error came from by a link to its docs; "render" says it.
  if (/^https?:/.test(where)) where = 'as it runs'
  if (__errors.indexOf(where + ': ' + text) < 0) __errors.push(where + ': ' + text)
}

var window = globalThis
window.addEventListener = function (type, fn) { (__listeners[type] = __listeners[type] || []).push(fn) }
window.removeEventListener = function (type, fn) {
  var list = __listeners[type] || []
  var i = list.indexOf(fn)
  if (i >= 0) list.splice(i, 1)
}
window.parent = { postMessage: function () {} }
window.postMessage = function () {}
window.matchMedia = function () { return { matches: false, addEventListener: function () {}, removeEventListener: function () {} } }
window.getComputedStyle = function (el) { var style = (el && el.style) || {}; return Object.assign({ getPropertyValue: function (k) { return style[k] || '' } }, style) }
window.innerWidth = 360
window.innerHeight = 640
window.setTimeout = function (fn) { __timers.push(fn); return __timers.length }
window.setInterval = window.setTimeout
window.clearTimeout = function () {}
window.clearInterval = function () {}
window.requestAnimationFrame = window.setTimeout
window.cancelAnimationFrame = function () {}
window.performance = window.performance || { now: function () { return 0 } }
window.navigator = { userAgent: 'piece-run' }
// The template compiler decodes entities with a scratch element (`<div foo="…">` for an
// attribute, the text for the rest); nothing else touches a document.
function __decode(raw) {
  return String(raw).replace(/&(lt|gt|amp|quot|apos|nbsp|#\d+|#x[0-9a-f]+);/gi, function (all, name) {
    var named = { lt: '<', gt: '>', amp: '&', quot: '"', apos: "'", nbsp: '\u00a0' }[name.toLowerCase()]
    if (named) return named
    var code = name[1] === 'x' || name[1] === 'X' ? parseInt(name.slice(2), 16) : parseInt(name.slice(1), 10)
    return isNaN(code) ? all : String.fromCharCode(code)
  })
}
function __scratch() {
  var html = ''
  return {
    style: {}, setAttribute: function () {}, appendChild: function () {},
    get innerHTML() { return html },
    set innerHTML(value) { html = String(value) },
    get textContent() { return __decode(html) },
    get children() {
      var match = /^<div foo="([\s\S]*)">/.exec(html)
      return [{ getAttribute: function () { return match ? __decode(match[1]) : '' } }]
    },
  }
}
window.document = {
  createElement: function () { return __scratch() },
  addEventListener: window.addEventListener,
  removeEventListener: window.removeEventListener,
  documentElement: { style: {}, dataset: {} },
  body: { style: {} },
}
window.console = window.console || { log: function () {}, warn: function () {}, error: function () {} }

// A node with the surface a piece reaches for through a template ref (style, classes, size,
// focus); its answers are a phone-sized element's.
function __node(tag) {
  var classes = []
  return {
    tag: tag, props: {}, children: [], parent: null, text: '',
    style: {}, dataset: {}, value: '', checked: false, ownerDocument: window.document,
    offsetWidth: 320, offsetHeight: 40, clientWidth: 320, clientHeight: 40, scrollWidth: 320, scrollHeight: 40,
    classList: {
      add: function (c) { if (classes.indexOf(c) < 0) classes.push(c) },
      remove: function (c) { var i = classes.indexOf(c); if (i >= 0) classes.splice(i, 1) },
      toggle: function (c) { var i = classes.indexOf(c); if (i >= 0) classes.splice(i, 1); else classes.push(c) },
      contains: function (c) { return classes.indexOf(c) >= 0 },
    },
    getBoundingClientRect: function () { return { x: 0, y: 0, top: 0, left: 0, right: 320, bottom: 40, width: 320, height: 40 } },
    setAttribute: function () {}, getAttribute: function () { return null }, removeAttribute: function () {},
    addEventListener: function () {}, removeEventListener: function () {},
    focus: function () {}, blur: function () {}, click: function () {},
    scrollTo: function () {}, scrollIntoView: function () {},
    querySelector: function () { return null }, querySelectorAll: function () { return [] },
    contains: function () { return false }, animate: function () { return { finished: Promise.resolve(), cancel: function () {} } },
  }
}
var __renderer = Vue.createRenderer({
  createElement: function (tag) { return __node(tag) },
  createText: function (text) { var n = __node('#text'); n.text = text; return n },
  createComment: function (text) { var n = __node('#comment'); n.text = text; return n },
  setText: function (node, text) { node.text = text },
  setElementText: function (el, text) { el.children = []; el.text = text },
  insert: function (child, parent, anchor) {
    if (child.parent) child.parent.children.splice(child.parent.children.indexOf(child), 1)
    child.parent = parent
    var at = anchor ? parent.children.indexOf(anchor) : -1
    if (at < 0) parent.children.push(child)
    else parent.children.splice(at, 0, child)
  },
  remove: function (child) {
    if (child.parent) child.parent.children.splice(child.parent.children.indexOf(child), 1)
    child.parent = null
  },
  parentNode: function (node) { return node.parent },
  nextSibling: function (node) {
    if (!node.parent) return null
    var list = node.parent.children
    return list[list.indexOf(node) + 1] || null
  },
  patchProp: function (el, key, prev, next) { el.props[key] = next },
})

// Any elastic-ui part: it renders every slot it is given, so the piece's own markup inside runs.
var __lib = new Proxy({}, {
  get: function (_, name) {
    return Vue.defineComponent({
      name: String(name),
      inheritAttrs: false,
      setup: function (_, ctx) {
        return function () {
          var out = []
          Object.keys(ctx.slots).forEach(function (key) {
            try { out.push(ctx.slots[key]({})) } catch (err) { __note('<' + String(name) + '> ' + key + ' slot', err) }
          })
          return Vue.h('div', null, out)
        }
      },
    })
  },
})

function __flush(rounds) {
  for (var r = 0; r < rounds && __timers.length; r++) {
    var due = __timers
    __timers = []
    due.forEach(function (fn) { try { if (typeof fn === 'function') fn(0) } catch (err) { __note('timer', err) } })
  }
}

function __send(step) {
  ;(__listeners.message || []).slice().forEach(function (fn) {
    try { fn({ data: { type: 'kolmi:props', step: step }, source: window.parent, origin: '*' }) } catch (err) { __note('step ' + step, err) }
  })
}

var __root = null
function __mount(definition, template) {
  try {
    definition.template = template
    var app = __renderer.createApp(definition)
    app.config.errorHandler = function (err, _, info) { __note(info || 'render', err) }
    __root = __node('root')
    app.mount(__root)
  } catch (err) {
    __note('mount', err)
  }
  __flush(3)
}

// What a student can do to the piece: every click, input and change handler in it, once each.
function __touch() {
  var seen = 0
  function walk(node) {
    if (seen > 60) return
    ;['onClick', 'onInput', 'onChange', 'onPointerdown', 'onKeydown'].forEach(function (key) {
      var fn = node.props && node.props[key]
      if (!fn) return
      seen++
      var event = { target: { value: '1', checked: true, dataset: {} }, currentTarget: {}, key: 'Enter', preventDefault: function () {}, stopPropagation: function () {} }
      try { (Array.isArray(fn) ? fn : [fn]).forEach(function (f) { f(event) }) } catch (err) { __note(key.slice(2).toLowerCase(), err) }
    })
    node.children.slice().forEach(walk)
  }
  if (__root) walk(__root)
  __flush(3)
}
