// How each topic looks in the index, by its number in the seed (`spring-boot/t<n>`): a logo when
// the topic is about one technology, an icon when it is about an idea. The color tints its tile.
import {
  AtSign, Box, Braces, FileCheck, FileUp, Globe, Layers, Link2, ListChecks, Repeat, Search, Send,
  Shapes, Share2, Sigma, SquarePen, Table, TriangleAlert, Waves,
} from '@lucide/vue'
import {
  DockerLogo, HibernateLogo, JavaLogo, JunitLogo, MavenLogo, MysqlLogo, PostmanLogo, SecurityLogo,
  SpringBootLogo, SpringLogo, ThymeleafLogo,
} from '../../components/routes/logos.js'

// One row per group of the seed, in its order.
const LOOKS = [
  [JavaLogo, 'amber'], [Globe, 'blue'], [SpringBootLogo, 'green'],
  [Shapes, 'violet'], [MavenLogo, 'pink'], [AtSign, 'amber'], [SpringLogo, 'green'],
  [Link2, 'violet'], [ThymeleafLogo, 'green'], [Search, 'cyan'],
  [Layers, 'amber'], [TriangleAlert, 'pink'], [Repeat, 'violet'],
  [Send, 'blue'], [Box, 'cyan'], [SquarePen, 'pink'], [FileCheck, 'green'], [FileUp, 'blue'],
  [Braces, 'amber'], [Box, 'cyan'], [Sigma, 'violet'], [Waves, 'blue'],
  [Table, 'cyan'], [MysqlLogo, 'blue'], [HibernateLogo, 'grey'], [Share2, 'violet'], [Search, 'amber'],
  [SecurityLogo, 'green'], [SecurityLogo, 'green'],
  [Braces, 'violet'], [Globe, 'cyan'], [PostmanLogo, 'amber'],
  [JunitLogo, 'green'], [DockerLogo, 'blue'],
  [ListChecks, 'pink'],
]

export function topicLook(key = '') {
  const n = Number(/^spring-boot\/[tp](\d+)$/.exec(key)?.[1])
  const look = LOOKS[n - 1]
  return look ? { icon: look[0], color: look[1] } : null
}
