import { reactive } from 'vue'
import { createI18n } from 'vue-i18n'
import { defaultLabels } from 'elastic-ui'
import en from '../locales/en.js'
import es from '../locales/es.js'
import esLibrary from '../locales/elastic-ui.es.js'

// The app's languages, each by its own name (what the switch shows).
export const LOCALES = { en: 'English', es: 'Español' }

const STORAGE_KEY = 'kolmi.locale'
const LIBRARY_LABELS = { en: defaultLabels, es: esLibrary }

function savedLocale() {
  try {
    const value = localStorage.getItem(STORAGE_KEY)
    return value && value in LOCALES ? value : null
  } catch {
    return null
  }
}

// A Spanish browser (es, es-ES, es-MX…) gets Spanish; anything else, English.
function browserLocale() {
  const lang = (typeof navigator !== 'undefined' && (navigator.languages?.[0] || navigator.language)) || ''
  return lang.toLowerCase().startsWith('es') ? 'es' : 'en'
}

const initial = savedLocale() || browserLocale()

export const i18n = createI18n({
  legacy: false,
  locale: initial,
  fallbackLocale: 'en',
  messages: { en, es },
})

// The labels elastic-ui is installed with. Reactive, so the parts that read them while they
// render follow a language switch in place, without remounting the app (which reset the
// sidebar).
export const libraryLabels = reactive({ ...LIBRARY_LABELS[initial] })

/** A message outside a component (lib code): the same `t` the templates use. */
export const t = (...args) => i18n.global.t(...args)

/** Whether a message exists, for labels looked up by a value from the backend. */
export const te = (key) => i18n.global.te(key, 'en')

/** The current language, for code that formats dates and numbers. */
export const currentLocale = () => i18n.global.locale.value

function applyToDocument(locale) {
  document.documentElement.lang = locale
  document.title = t('app.title')
}

if (typeof document !== 'undefined') applyToDocument(initial)

export function setLocale(locale) {
  if (!(locale in LOCALES) || locale === currentLocale()) return
  Object.assign(libraryLabels, LIBRARY_LABELS[locale])
  i18n.global.locale.value = locale
  applyToDocument(locale)
  try {
    localStorage.setItem(STORAGE_KEY, locale)
  } catch {
    // Private mode or blocked storage: the choice lasts until the tab closes.
  }
}

let borrowed = 0
let beforeBorrow = null

/**
 * Show the app in `locale` for a while without saving the choice, and return the function that
 * puts the previous language back. For content that exists in one language only (a course), so
 * the interface around it does not speak another one. Several views can borrow at once (the new
 * one mounts before the old one leaves): the language comes back when the last one lets go.
 */
export function borrowLocale(locale) {
  if (!(locale in LOCALES)) return () => {}
  if (borrowed === 0) beforeBorrow = currentLocale()
  borrowed += 1
  Object.assign(libraryLabels, LIBRARY_LABELS[locale])
  i18n.global.locale.value = locale
  applyToDocument(locale)
  let released = false
  return () => {
    if (released) return
    released = true
    borrowed -= 1
    if (borrowed > 0) return
    Object.assign(libraryLabels, LIBRARY_LABELS[beforeBorrow])
    i18n.global.locale.value = beforeBorrow
    applyToDocument(beforeBorrow)
  }
}
