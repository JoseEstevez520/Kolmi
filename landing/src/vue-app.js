import { ElasticUi } from 'elastic-ui'

// Each Vue root (a section rendered at build time, an island in the browser) is an app of its
// own, and each gets the library here. Its labels come from the root itself, in the page's
// language (`useCopy` in i18n.js), as this file doesn't know which page it is on.
export default (app) => {
  app.use(ElasticUi)
}
