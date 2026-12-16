import assert from 'node:assert/strict'
import test from 'node:test'
import {
  AlignJustify,
  ArrowDownToLine,
  ArrowLeftRight,
  ArrowRight,
  CircleDot,
  Clock,
  Equal,
  Gauge,
  GaugeCircle,
  Image,
  Layers,
  Layers2,
  Lightbulb,
  Link,
  Minus,
  Palette,
  Plus,
  Puzzle,
  Rabbit,
  Turtle,
  Type,
  Wrench,
  Zap,
} from '@lucide/vue'
import {
  NEUTRAL_ICON,
  askOptionIcon,
  axisIcon,
  relationIcon,
} from '../src/lib/explore-icons.js'

test('axis icons name the four Explore axes and fall back to a neutral mark', () => {
  assert.equal(axisIcon('visual'), Palette)
  assert.equal(axisIcon('depth'), Layers)
  assert.equal(axisIcon('density'), AlignJustify)
  assert.equal(axisIcon('pace'), Gauge)
  assert.equal(NEUTRAL_ICON, CircleDot)
  for (const unknown of ['', null, undefined, 'future']) assert.equal(axisIcon(unknown), NEUTRAL_ICON)
})

test('ask option icons map every backend value for its axis', () => {
  const cases = [
    ['visual', false, Type],
    ['visual', true, Image],
    ['visual', 'text', Type],
    ['visual', 'visual', Image],
    ['depth', 'overview', Layers],
    ['depth', 'balanced', Layers2],
    ['depth', 'deep', ArrowDownToLine],
    ['density', 'concise', Minus],
    ['density', 'balanced', Equal],
    ['density', 'rich', Plus],
    ['pace', 'calm', Turtle],
    ['pace', 'steady', GaugeCircle],
    ['pace', 'fast', Rabbit],
  ]
  for (const [axis, value, icon] of cases) assert.equal(askOptionIcon(axis, value), icon)
  assert.equal(askOptionIcon('density', 'tiny'), NEUTRAL_ICON)
  assert.equal(askOptionIcon('pace', null), NEUTRAL_ICON)
  assert.equal(askOptionIcon('unknown', 'concise'), NEUTRAL_ICON)
  assert.equal(askOptionIcon('visual', 'other'), NEUTRAL_ICON)
})

test('relation icons map all eight allowed relations and fall back to a neutral mark', () => {
  const cases = [
    ['part_of', Puzzle],
    ['leads_to', ArrowRight],
    ['causes', Zap],
    ['example_of', Lightbulb],
    ['contrasts', ArrowLeftRight],
    ['precedes', Clock],
    ['used_in', Wrench],
    ['related', Link],
  ]
  for (const [relation, icon] of cases) assert.equal(relationIcon(relation), icon)
  assert.equal(relationIcon('unknown'), NEUTRAL_ICON)
  assert.equal(relationIcon(''), NEUTRAL_ICON)
})
