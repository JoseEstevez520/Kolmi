// «Spring Boot»: each page is a component. The key is the page's `route_key` in the seed; the
// folder is named after the topic, so reordering the course only touches this list.
export default {
  'spring-boot/t1': () => import('./java/Theory.vue'),
  'spring-boot/p1': () => import('./java/Practice.vue'),
  'spring-boot/t2': () => import('./web/Theory.vue'),
  'spring-boot/p2': () => import('./web/Practice.vue'),
  'spring-boot/t3': () => import('./why-boot/Theory.vue'),
  'spring-boot/p3': () => import('./why-boot/Practice.vue'),
  'spring-boot/t4': () => import('./java-needed/Theory.vue'),
  'spring-boot/p4': () => import('./java-needed/Practice.vue'),
  'spring-boot/t5': () => import('./maven/Theory.vue'),
  'spring-boot/p5': () => import('./maven/Practice.vue'),
  'spring-boot/t6': () => import('./annotations/Theory.vue'),
  'spring-boot/p6': () => import('./annotations/Practice.vue'),
  'spring-boot/t7': () => import('./beans/Theory.vue'),
  'spring-boot/p7': () => import('./beans/Practice.vue'),
  'spring-boot/t8': () => import('./controllers/Theory.vue'),
  'spring-boot/p8': () => import('./controllers/Practice.vue'),
  'spring-boot/t9': () => import('./thymeleaf/Theory.vue'),
  'spring-boot/p9': () => import('./thymeleaf/Practice.vue'),
}
