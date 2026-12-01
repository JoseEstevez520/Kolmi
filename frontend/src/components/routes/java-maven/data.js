import { reactive } from 'vue'

// What a scene's figure draws comes from the lesson's data. A scene only hands its figure the step,
// so the page carries the rest in a `java-maven.data` node (in its first block, which is always on
// screen before any scene), and each figure reads its own part from here by name.
const store = reactive({})
export const setFigures = (figures) => Object.assign(store, figures)
export const figureData = (name) => store[name] || {}
