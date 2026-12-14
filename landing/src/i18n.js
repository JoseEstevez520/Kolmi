import { defaultLabels, provideLabels } from 'elastic-ui'
import en from './locales/en.js'
import es from './locales/es.js'
import esLibrary from '../../frontend/src/locales/elastic-ui.es.js'

// Each language is a page of its own: Spanish at `/`, English at `/en/`. Nothing here reads the
// browser or the document, so the built HTML is the same for every visitor and the crawlers read
// the text of the page they asked for.
export const SITE_URL = 'https://kolmi.es'
export const DEFAULT_LOCALE = 'es'
export const PATHS = { es: '/', en: '/en/' }
export const LANGUAGE_NAMES = { es: 'Español', en: 'English' }
export const OG_LOCALE = { es: 'es_ES', en: 'en_US' }

const MESSAGES = { en, es }
const LIBRARY_LABELS = { en: defaultLabels, es: esLibrary }

export function otherLocale(locale) {
  return locale === 'es' ? 'en' : 'es'
}

/** The texts of a language, for code that only reads them (the head, the switch). */
export function copyFor(locale) {
  return MESSAGES[locale]
}

/**
 * The texts of a language, for a component's root. It also gives elastic-ui's parts below it
 * their labels in that language. Each Vue root is its own app when it is rendered, so every root
 * calls this with the locale it was given.
 */
export function useCopy(locale) {
  provideLabels(LIBRARY_LABELS[locale])
  return MESSAGES[locale]
}
