import springBoot from './spring-boot/index.js'

// The pages written by hand, by the `route_key` the seed gives them. A page with no entry here
// is shown as not written yet.
const PAGES = { ...springBoot }

export const contentFor = (key) => PAGES[key] || null
