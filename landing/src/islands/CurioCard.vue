<script setup>
import { ref } from 'vue'
import { ArrowUpRight } from '@lucide/vue'
import { Card } from 'elastic-ui'
import { useCopy } from '../i18n.js'

// Curio's card in the ecosystem is Curio itself: a line to read where its own name is the word to
// click, and its explanation opens right there, as Curio does (Jose: "como si fuera una palabra de
// Curio"). The click makes it an island; the rest of the section is plain HTML.
const props = defineProps({ locale: { type: String, required: true } })
const copy = useCopy(props.locale)
const item = copy.ecosystem.items.find((entry) => entry.scene === 'curio')

const curioOpen = ref(true) // open from the start, already explained (Jose: "que venga hecho")
</script>

<template>
  <Card variant="ghost" size="md" class="eco curio sm:col-span-2" :class="{ open: curioOpen }">
    <img src="/ecosystem/curio-blob.png" alt="" class="logo" aria-hidden="true" />
    <div class="read">
      <p class="line">
        {{ item.before
        }}<button
          type="button"
          class="word"
          :aria-expanded="curioOpen"
          aria-controls="curio-pop"
          @click="curioOpen = !curioOpen"
        >{{ item.title }}</button>{{ item.after }}
      </p>
      <div v-show="curioOpen" id="curio-pop" class="pop" role="region" :aria-label="item.title">
        <p class="pop-head"><strong>{{ item.title }}</strong> <span>{{ item.kind }}</span></p>
        <p class="m-0 text-sm leading-relaxed text-fg-secondary">{{ item.text }}</p>
        <a :href="item.href" target="_blank" rel="noopener" class="pop-link">
          {{ item.link }}<ArrowUpRight class="size-3.5" aria-hidden="true" />
        </a>
      </div>
      <p v-show="!curioOpen" class="hint">{{ item.hint }}</p>
    </div>
  </Card>
</template>

<style scoped>
/* The base every ecosystem card shares (LinksSection.vue), as this one is drawn apart. */
.eco {
  position: relative;
  min-height: 11rem;
  justify-content: flex-end;
  transition: filter 200ms ease;
}
.eco:hover {
  filter: brightness(1.03) saturate(1.08);
}
.logo {
  position: absolute;
  pointer-events: none;
  transition: transform 500ms cubic-bezier(0.22, 1, 0.36, 1);
}

/* Curio: its pale reading blue; the blob peeks in from the corner and leans out on hover. */
.curio {
  justify-content: flex-start;
  background:
    radial-gradient(70% 90% at 100% 100%, #bcdcff 0%, transparent 60%),
    linear-gradient(160deg, #f4f9ff 0%, #e3efff 100%);
}
.curio .logo {
  right: -0.6rem;
  bottom: -1.6rem;
  width: 8.5rem;
  transform: rotate(-10deg);
}
.curio:hover .logo,
.curio.open .logo {
  transform: rotate(-4deg) translate(-0.3rem, -0.5rem);
}
.read {
  position: relative;
  padding: 0 1.5rem;
  max-width: 78%;
}
.line {
  margin: 0;
  font-family: Georgia, 'Times New Roman', serif;
  font-size: 1.45rem;
  line-height: 1.4;
  color: #111827;
}
/* As in Curio: nothing marks the word at rest beyond the pointer; it lights up when touched. */
.word {
  margin: 0 -0.12em; /* the highlight reaches past the word, its spacing stays the sentence's */
  padding: 0 0.12em;
  border: 0;
  border-radius: 0.2em;
  background: transparent;
  font: inherit;
  color: inherit;
  cursor: pointer;
  transition: background 150ms ease;
}
.word:hover,
.word:focus-visible,
.open .word {
  background: #bfdbfe;
  outline: none;
}
.pop {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
  max-width: 19rem;
  margin-top: 0.6rem;
  padding: 0.75rem 0.9rem;
  border: 1px solid #dbe6f7;
  border-radius: 0.9rem;
  background: #fff;
  font-size: 0.85rem;
  line-height: 1.5;
  color: #4b5563;
  box-shadow: 0 12px 28px rgb(37 99 235 / 0.12);
  animation: pop-in 220ms cubic-bezier(0.22, 1, 0.36, 1);
}
.pop p {
  margin: 0;
}
.pop-head strong {
  color: #111827;
}
.pop-head span {
  font-style: italic;
  color: #6b7280;
}
.pop-link {
  display: inline-flex;
  align-items: center;
  gap: 0.2rem;
  width: fit-content;
  font-weight: 550;
  color: #2563eb;
  text-decoration: none;
}
.pop-link:hover {
  text-decoration: underline;
}
.hint {
  margin: 0.5rem 0 0;
  font-size: 0.8rem;
  color: #6b7f9e;
}
@keyframes pop-in {
  from {
    opacity: 0;
    transform: translateY(4px) scale(0.98);
  }
}

@media (prefers-reduced-motion: reduce) {
  .logo {
    transition: none;
  }
  .pop {
    animation: none;
  }
}
</style>
