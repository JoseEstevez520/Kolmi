// «Spring Boot»: each page is a component. The key is the page's `route_key` in the seed; the
// folder is named after the topic, so reordering the course only touches this list.
export default {
  'spring-boot/t1': () => import('./java/Theory.vue'),
  'spring-boot/p1': () => import('./java/Practice.vue'),
}
