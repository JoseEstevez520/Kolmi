import { siGithub, siX } from 'simple-icons'
import { linkedin } from './linkedin.js'

/** How to reach me, as the contact links of my portfolio: GitHub, X and LinkedIn. */
export function socialsFor(copy) {
  return [
    { icon: siGithub, label: 'JoseEstevez520', href: copy.links.github },
    { icon: siX, label: '@JoseEstevez520', href: copy.links.x },
    { icon: linkedin, label: 'Jose Estévez', href: copy.links.linkedin },
  ]
}
