import ScopeLab from '../scopes/ScopeLab.vue'
import Stage from '../scopes/Stage.vue'
import { ScTile } from '../scopes/Tile.js'

// The lesson «Los scopes de un bean»: how its scenes are drawn and how its lab works. What it says
// (the code, the people, the replies, the goals) comes from the lesson's data. Every scene is the same
// stage with other steps, which it gets in the scene's `data`.
export const figures = { 'sc.stage': Stage }

export const components = {
  'sc.lab': ScopeLab,
  'sc.tile': ScTile,
}

export const icons = {}
