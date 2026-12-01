import { inject } from 'vue'

// Where the page's neighbours are, for the card that ends a page.
export const NAV = Symbol('route-nav')
export const useReaderNav = () => inject(NAV)
