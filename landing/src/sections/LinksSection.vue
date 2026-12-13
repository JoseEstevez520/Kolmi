<script setup>
import { ref } from 'vue'
import { ArrowUpRight } from '@lucide/vue'
import { Card, CardDescription, CardHeader, CardTitle } from 'elastic-ui'
import LandingSection from '../components/LandingSection.vue'
import { copy } from '../i18n.js'

// The README's ecosystem list, each entry a card that is its link (USAGE 12) but Curio's: two columns, one
// on a phone. Each card is dressed whole in its project's own look, with nothing splitting it
// (Jose, 2026-12-13: "personalizado, el fondo de la card"): Curio on its pale blue with the blob
// peeking in, across the top; elastic-ui on its pastel aurora with its black mark; SkillNet, where
// the ideas began, on its green.
// Curio's card is Curio itself: a line to read where its own name is the word to click, and its
// explanation opens right there, as Curio does (Jose: "como si fuera una palabra de Curio").
const curioOpen = ref(true) // open from the start, already explained (Jose: "que venga hecho")

const LOGOS = {
  curio: '/ecosystem/curio-blob.png',
  elastic: '/ecosystem/elastic-ui.png',
  skillnet: '/ecosystem/skillnet.png',
}
</script>

<template>
  <LandingSection v-for="group in [copy.ecosystem]" :key="group.title" :title="group.title">
    <div class="grid gap-4 sm:grid-cols-2">
      <template v-for="item in group.items" :key="item.href">
        <!-- Curio: the whole width on top; not a link card but a line to read, its name the word to click. -->
        <Card v-if="item.scene === 'curio'" variant="ghost" size="md" class="eco curio sm:col-span-2" :class="{ open: curioOpen }">
          <img :src="LOGOS.curio" alt="" class="logo" aria-hidden="true" />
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

        <!-- elastic-ui: plain, a link card on its aurora with its mark; the interactive one is
             Curio's, so the two don't read alike (Jose, 2026-12-13). -->
        <Card v-else :href="item.href" variant="ghost" size="md" :class="['eco', item.scene]">
          <img v-if="LOGOS[item.scene]" :src="LOGOS[item.scene]" alt="" class="logo" aria-hidden="true" />
          <!-- SkillNet's mark sits in the top corner, so its text can take the full width. -->
          <CardHeader class="relative" :class="item.scene === 'skillnet' ? 'pr-20' : 'max-w-[68%]'">
            <CardTitle class="justify-start text-lg font-semibold">{{ item.title }}</CardTitle>
            <!-- A blank line in the text starts a new paragraph; the first one leads. -->
            <CardDescription
              v-for="(para, i) in item.text.split('\n\n')"
              :key="i"
              :class="i === 0 && item.text.includes('\n\n') ? 'font-medium text-fg' : 'text-fg-secondary'"
            >
              {{ para }}
            </CardDescription>
          </CardHeader>
        </Card>
      </template>
    </div>
  </LandingSection>
</template>

<style scoped>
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

/* SkillNet: where Kolmi's ideas began; its green and its round mark. */
.skillnet {
  background:
    radial-gradient(70% 110% at 100% 50%, #8fd3ab 0%, transparent 70%),
    radial-gradient(60% 90% at 0% 100%, #b5e3c6 0%, transparent 70%),
    linear-gradient(160deg, #dff3e7 0%, #c4e8d2 100%);
}
.skillnet .logo {
  right: 1.5rem;
  top: 1.5rem;
  width: 3.5rem;
}
.skillnet:hover .logo {
  transform: rotate(-6deg) scale(1.04);
}

/* elastic-ui: its pastel aurora and black mark, which stretches on hover. */
.elastic {
  background:
    radial-gradient(55% 75% at 10% 10%, #c3d8ff 0%, transparent 70%),
    radial-gradient(55% 75% at 90% 15%, #dccbff 0%, transparent 70%),
    radial-gradient(60% 80% at 75% 100%, #f8cde0 0%, transparent 70%),
    radial-gradient(50% 70% at 15% 100%, #fde0c4 0%, transparent 70%),
    #f4f1f8;
}
.elastic .logo {
  right: 2rem;
  top: 50%;
  width: 6rem;
  transform: translateY(-50%);
}
.elastic:hover .logo {
  transform: translateY(-50%) scaleX(1.1) scaleY(0.94);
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
