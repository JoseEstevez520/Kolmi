<script setup>
import { Card, CardDescription, CardHeader, CardTitle } from 'elastic-ui'
import LandingSection from '../components/LandingSection.vue'
import { useCopy } from '../i18n.js'

const props = defineProps({ locale: { type: String, required: true } })
const copy = useCopy(props.locale)

// The README's ecosystem list, each entry a card that is its link (USAGE 12) but Curio's: two columns, one
// on a phone. Each card is dressed whole in its project's own look, with nothing splitting it
// (Jose, 2026-12-13: "personalizado, el fondo de la card"): Curio on its pale blue with the blob
// peeking in, across the top; elastic-ui on its pastel aurora with its black mark; SkillNet, where
// the ideas began, on its green.

const LOGOS = {
  elastic: '/ecosystem/elastic-ui.png',
  skillnet: '/ecosystem/skillnet.png',
}
</script>

<template>
  <LandingSection v-for="group in [copy.ecosystem]" :key="group.title" :title="group.title">
    <div class="grid gap-4 sm:grid-cols-2">
      <template v-for="item in group.items" :key="item.href">
        <!-- Curio: the whole width on top; an island (CurioCard), in the `curio` slot. -->
        <slot v-if="item.scene === 'curio'" name="curio" />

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
}
</style>
