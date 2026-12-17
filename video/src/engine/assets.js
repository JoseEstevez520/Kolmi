// Page assets the worker writes beside the plan: window.__VIDEO__.images maps an image id to its
// file, credit and size. main.js hands that map to the engine here, and the Image piece's layout
// reads it. With no asset for an id (the validator, previews, a worker that has not sourced one),
// the piece falls back to a 3:2 grey box and the credit "credit shown here", so the layout stays
// pure given the assets it is handed.

let assets = {}

/** The worker's window.__VIDEO__.images: id -> { src, credit, width, height }. */
export function setAssets(a) {
  assets = a ?? {}
}

/** One image's asset, or null when nothing was sourced for that id. */
export function getAsset(id) {
  return assets[id] ?? null
}

/** The whole map, for tooling and tests. */
export function getAssets() {
  return assets
}
