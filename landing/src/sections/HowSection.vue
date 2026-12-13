<script setup>
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from 'elastic-ui'
import LandingSection from '../components/LandingSection.vue'
import RichParas from '../components/RichParas.vue'
import { useCopy } from '../i18n.js'

// How the pass works: the replay (a made-up, shortened night, in the `replay` slot, an island) and
// then the README's table. The text and the table are plain HTML, so they are in the built page.
const props = defineProps({ locale: { type: String, required: true } })
const copy = useCopy(props.locale)
</script>

<template>
  <LandingSection id="how" :title="copy.how.title">
    <RichParas :text="copy.how.body" />

    <slot name="replay" />

    <Table :aria-label="copy.how.table.label">
      <TableHeader>
        <TableRow>
          <TableHead v-for="(head, i) in copy.how.table.head" :key="i">{{ head }}</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        <TableRow v-for="row in copy.how.table.rows" :key="row[0]">
          <TableCell class="font-medium text-fg">{{ row[0] }}</TableCell>
          <TableCell>{{ row[1] }}</TableCell>
          <TableCell>{{ row[2] }}</TableCell>
        </TableRow>
      </TableBody>
    </Table>

  </LandingSection>
</template>
