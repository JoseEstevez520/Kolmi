<script setup>
import { File, Folder } from '@lucide/vue'
import RCode from '../../../components/routes/RCode.vue'
import { TREE } from './tree.js'

// The tree of a project, filling in as each part is told.
const props = defineProps({ step: { type: Number, required: true } })
// The step each row appears at, and the rows each step talks about.
const born = { root: 0, pom: 0, src: 1, java: 1, package: 1, app: 2, resources: 3, properties: 3, templates: 4, static: 4, test: 5, target: 6 }
const focus = [['pom'], ['java', 'package'], ['app'], ['resources', 'properties'], ['templates', 'static'], ['test'], ['target']]
const side = [
  null,
  { title: 'Primera línea del fichero', code: 'package com.ejemplo.tienda;' },
  {
    title: 'TiendaApplication.java',
    code: `@SpringBootApplication
public class TiendaApplication {
    public static void main(String[] args) {
        SpringApplication.run(TiendaApplication.class, args);
    }
}`,
  },
  { title: 'application.properties', code: 'server.port=8080', lang: 'props' },
  null,
  null,
  null,
]
</script>

<template>
  <div class="grid items-center gap-4" :class="side[step] ? 'md:grid-cols-[minmax(0,1fr)_minmax(0,1.35fr)]' : ''">
    <div class="rt-window mx-auto w-full max-w-sm p-3 font-mono text-label">
      <div
        v-for="n in TREE"
        :key="n.id"
        class="rt-move flex items-center gap-2 rounded-lg py-[3px] pr-2"
        :class="[props.step < born[n.id] && 'opacity-0', focus[step].includes(n.id) ? 'rt-part rt-amber !rounded-lg font-semibold' : '']"
        :style="{ paddingLeft: `${n.depth * 0.8 + 0.5}rem` }"
      >
        <component :is="n.kind === 'folder' ? Folder : File" class="size-4 flex-none text-fg-muted" aria-hidden="true" />
        <span class="truncate">{{ n.name }}</span>
      </div>
    </div>
    <div v-if="side[step]" :key="step" class="rt-appear min-w-0">
      <RCode :code="side[step].code" :lang="side[step].lang || 'java'" :title="side[step].title" class="rt-small" />
    </div>
  </div>
</template>
