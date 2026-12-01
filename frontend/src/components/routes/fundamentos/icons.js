import { markRaw } from 'vue'
import { iconFor } from '../../../lib/openui/icons.js'
import { JavaLogo, SpringBootLogo, SpringLogo } from '../logos.js'
import { icons } from './iconset.js'

// A name in a lesson's data -> the component to draw: a brand logo, or an icon. (It does not use
// ../icons.js, which loads the pieces files and would loop back here.)
const LOGOS = { java: JavaLogo, spring: SpringLogo, 'spring-boot': SpringBootLogo }
export const logo = (name) => LOGOS[name] || iconFor(name) || icons[name]
export const icon = (name) => (typeof name === 'string' ? markRaw(logo(name)) : name)
