// «Spring Boot»: the pages still written as a component. The key is the page's `route_key` in the
// seed. The rest are data (see the pieces/ folder of the reader).
export default {
  'spring-boot/t7': () => import('./beans/Theory.vue'),
  'spring-boot/p7': () => import('./beans/Practice.vue'),
  'spring-boot/t9': () => import('./thymeleaf/Theory.vue'),
  'spring-boot/p9': () => import('./thymeleaf/Practice.vue'),
}
