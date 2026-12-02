import { ref } from 'vue'

// The last crumb's name, for a screen that names itself (a note, by its title). Empty leaves the
// breadcrumbs with the screen's own default.
export const crumbTitle = ref('')

// The Route a Routes screen belongs to ({ id, title }), so its breadcrumbs go one level deeper than
// the list: Routes, the Route, and then the screen itself. Null until the Route has loaded.
export const routeCrumb = ref(null)
