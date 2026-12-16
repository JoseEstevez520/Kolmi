// A computed Set of the image URLs an OpenUI view may draw. Explore provides it from the
// view's own sources; pages and chat answers don't, so any `https` URL is allowed there.
export const ALLOWED_IMAGES = Symbol('kolmi:allowed-images')
