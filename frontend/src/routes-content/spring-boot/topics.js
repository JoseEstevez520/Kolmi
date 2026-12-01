// How each topic looks in the index, by its number in the seed (`spring-boot/t<n>`): a logo when
// the topic is about one technology, an icon when it is about an idea. The color tints its tile.
import {
  Box, FileCheck, FileUp, Globe, Layers, Link2, ListChecks, Repeat, Search, Share2, Server,
  SquarePen, Waves,
} from '@lucide/vue'
import {
  DockerLogo, HibernateLogo, JavaLogo, JunitLogo, MavenLogo, MysqlLogo, PostmanLogo, SecurityLogo,
  SpringBootLogo, SpringLogo, ThymeleafLogo,
} from '../../components/routes/logos.js'

const LOOKS = [
  [SpringBootLogo, 'green'], [Globe, 'blue'],
  [MavenLogo, 'pink'], [SpringLogo, 'green'],
  [Link2, 'violet'], [ThymeleafLogo, 'green'], [Search, 'cyan'],
  [Layers, 'amber'], [Repeat, 'violet'],
  [SquarePen, 'pink'], [FileCheck, 'green'], [FileUp, 'blue'],
  [JavaLogo, 'amber'], [Box, 'cyan'], [Waves, 'blue'],
  [HibernateLogo, 'grey'], [Share2, 'violet'], [MysqlLogo, 'blue'],
  [SecurityLogo, 'green'], [SecurityLogo, 'green'],
  [Server, 'cyan'], [PostmanLogo, 'amber'],
  [JunitLogo, 'green'], [DockerLogo, 'blue'],
  [ListChecks, 'pink'],
]

export function topicLook(key = '') {
  const n = Number(/^spring-boot\/[tp](\d+)$/.exec(key)?.[1])
  const look = LOOKS[n - 1]
  return look ? { icon: look[0], color: look[1] } : null
}
