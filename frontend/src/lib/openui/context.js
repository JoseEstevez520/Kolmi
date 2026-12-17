// A computed Set of the image URLs an OpenUI view may draw. Explore provides it from the
// view's own sources; pages and chat answers don't, so any `https` URL is allowed there.
export const ALLOWED_IMAGES = Symbol('kolmi:allowed-images')

// Explore's piece selection: every top-level block provides its statement name, and the Explore
// body provides the current selection and busy piece to the catalogue renderers, so any part they
// draw can report itself as a selectable grain (a cell, a card, a chart mark, a diagram node…).
export const EXPLORE_PARTS = Symbol('kolmi:explore-parts')
export const EXPLORE_PIECE_REF = Symbol('kolmi:explore-piece-ref')
export const EXPLORE_SELECTION = Symbol('kolmi:explore-selection')
export const EXPLORE_BUSY = Symbol('kolmi:explore-busy')
export const EXPLORE_PICK = Symbol('kolmi:explore-pick')
// Whether the view's commissioned pieces are still being built after it was written.
export const EXPLORE_BUILDING = Symbol('kolmi:explore-building')
