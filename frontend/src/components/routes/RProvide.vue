<script setup>
import { provide } from 'vue'
import { READER } from './reader.js'

// Gives the blocks inside it the reader of this page. A new page makes a new one.
const props = defineProps({ reader: { type: Object, required: true } })
provide(READER, props.reader)
</script>

<template><slot /></template>
