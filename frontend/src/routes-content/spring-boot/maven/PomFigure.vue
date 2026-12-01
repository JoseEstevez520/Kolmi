<script setup>
import { computed } from 'vue'
import RCode from '../../../components/routes/RCode.vue'

// The pom.xml, one part at a time, with a map of where that part sits in the file.
const props = defineProps({ step: { type: Number, required: true } })
const parts = ['parent', 'Tu proyecto', 'properties', 'dependencies', 'build']
const on = computed(() => [[], [1], [2], [3], [0], [4]][props.step])
const code = computed(
  () =>
    [
      `<project>
    <modelVersion>4.0.0</modelVersion>
    <!-- dentro van las partes -->
</project>`,
      `<groupId>com.ejemplo</groupId>
<artifactId>tienda</artifactId>
<version>0.0.1-SNAPSHOT</version>`,
      `<properties>
    <java.version>25</java.version>
</properties>`,
      `<dependencies>
    <dependency>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-starter-webmvc</artifactId>
    </dependency>
</dependencies>`,
      `<parent>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-parent</artifactId>
    <version>4.2.0</version>
</parent>`,
      `<build>
    <plugins>
        <plugin>
            <groupId>org.springframework.boot</groupId>
            <artifactId>spring-boot-maven-plugin</artifactId>
        </plugin>
    </plugins>
</build>`,
    ][props.step],
)
</script>

<template>
  <div class="grid items-center gap-4 md:grid-cols-[10rem_1fr]">
    <div class="rt-window p-3">
      <div class="mb-2 font-mono text-meta text-fg-muted">pom.xml</div>
      <div class="grid gap-1.5">
        <div v-for="(p, i) in parts" :key="p" class="rt-part rt-move !rounded-xl px-3 py-2 text-label font-semibold" :class="on.includes(i) ? 'rt-pink rt-lit' : 'rt-grey'">{{ p }}</div>
      </div>
    </div>
    <div :key="step" class="rt-appear min-w-0"><RCode :code="code" lang="xml" :title="step === 0 ? 'pom.xml (resumido)' : 'pom.xml (un trozo)'" /></div>
  </div>
</template>
