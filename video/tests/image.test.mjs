import test from 'node:test'
import assert from 'node:assert/strict'
import { createParser } from '@openuidev/lang-core'
import { buildLibrary } from '../src/catalog/index.js'
import { toVideo } from '../src/engine/model.js'
import { compose, layoutVideo } from '../src/engine/layout.js'
import { pieceTable } from '../src/catalog/subjects.js'
import { zoomRuns } from '../src/engine/stage.js'
import { setAssets } from '../src/engine/assets.js'
import { validatePlan } from '../src/validate.js'
import image from '../src/pieces/image.js'

// The Image piece: the model names a picture by an id it was given; the engine composes it, writes
// its caption and credit, and gives it a slow Ken Burns zoom. The validator checks the id against
// the images the worker sourced (ctx.images).

const parse = (src) => toVideo(createParser(buildLibrary({}, 'educational').toJSONSchema(), 'Video').parse(src).root)
const lay = (src) => layoutVideo(parse(src), pieceTable())
const plan = (body) => `root = Video("t", [s])\ns = Screen("T", [b])\n${body}\nb = Beat("x.", [pic])`

test('the validator checks an image id against the images it was given', () => {
  const src = plan('pic = Image("commons:Foo.jpg")')
  const denied = validatePlan(src, 'educational', { images: ['file:12', 'commons:Bar.png'] })
  assert.equal(denied.ok, false)
  assert.ok(
    denied.errors.some((e) => e.message === 'Image: "commons:Foo.jpg" is not one of the images you were given (file:12, commons:Bar.png)'),
    JSON.stringify(denied.errors),
  )
  assert.equal(validatePlan(src, 'educational', { images: ['commons:Foo.jpg'] }).ok, true, 'an allowed id passes')
  assert.equal(validatePlan(src, 'educational').ok, true, 'without ctx.images any id passes')
})

test('the image id and caption are limited', () => {
  const id = plan(`pic = Image("${'x'.repeat(151)}")`)
  assert.ok(validatePlan(id, 'educational').errors.some((e) => e.message.includes('151 characters')))
  const cap = plan(`pic = Image("a", "${'y'.repeat(61)}")`)
  assert.ok(validatePlan(cap, 'educational').errors.some((e) => e.message.includes('caption is 61')))
})

test('the layout keeps the asset\'s aspect, falls back to 3:2 and writes caption and credit', () => {
  setAssets({ 'file:1': { src: 'images/1.jpg', credit: 'Image: Ada, CC BY-SA 4.0, Wikimedia Commons', width: 1600, height: 800 } })
  const withAsset = image.layout('p', { id: 'file:1', caption: 'A map' }, 150, { x: 90, w: 1180 })
  const img = withAsset.prims.find((p) => p.k === 'p')
  assert.equal(img.h, 590, 'a 2:1 picture in a 1180 box is bound by its width')
  const tall = image.layout('t', { id: 'file:1', caption: 'A map' }, 150, { x: 90, w: 1180, h: 500 }).prims.find((p) => p.k === 't')
  assert.equal(tall.h, 500 - (46 + 16 + 40 + 16), 'a short room leaves the caption and credit their height')
  assert.ok(Math.abs(img.w / img.h - 2) < 0.01, 'keeps the 2:1 aspect of the asset')
  assert.match(img.html, /src="images\/1\.jpg"/)
  assert.match(img.html, /alt="A map"/)
  assert.ok(img.c.includes('image') && img.c.includes('zoom'))
  assert.ok(withAsset.prims.find((p) => p.k === 'p.caption'), 'the caption is a primitive')
  assert.equal(withAsset.prims.find((p) => p.k === 'p.credit').t, 'Image: Ada, CC BY-SA 4.0, Wikimedia Commons')

  setAssets({})
  const without = image.layout('p', { id: 'file:1' }, 150, { x: 90, w: 1180 })
  const bare = without.prims.find((p) => p.k === 'p')
  assert.ok(Math.abs(bare.w / bare.h - 1.5) < 0.01, 'without an asset the box is 3:2')
  assert.equal(bare.html, '', 'no <img> without an asset')
  assert.equal(without.prims.find((p) => p.k === 'p.credit').t, 'credit shown here')
})

test('alone, the image is scaled to fill the room; beside a Timeline it takes the wider column', () => {
  const alone = lay(plan('pic = Image("file:1", "A map")'))[0].prims.find((p) => p.k === 'pic')
  assert.ok(alone.h * (alone.s ?? 1) >= 520, 'a lone image takes most of the height of the frame')

  const two = lay('root = Video("t", [s])\ns = Screen("T", [b])\npic = Image("file:1", "A map")\ntl = Timeline([["a", "One"], ["b", "Two"]])\nb = Beat("x.", [pic, tl])')[0]
  const img = two.prims.find((p) => p.k === 'pic')
  const tl = two.prims.find((p) => p.k === 'tl.a.label')
  const centre = (p) => p.x + (p.w * (p.s ?? 1)) / 2
  assert.ok(centre(img) < 960 && centre(tl) > 960, 'the image takes one column and the Timeline the other')
  assert.ok(centre(img) < centre(tl), 'the image is on the wider left column')
})

test('a mark solid on the image lights it and never dims a lone image', () => {
  const beats = lay('root = Video("t", [s])\ns = Screen("T", [b1, b2])\npic = Image("file:1", "A map")\nb1 = Beat("x.", [pic])\nb2 = Beat("y.", [], 0, {"pic": "solid"})')
  const lit = beats[1].prims.find((p) => p.k === 'pic')
  assert.ok(/\bsolid\b/.test(lit.c), 'the image itself is outlined')
  assert.ok(beats[1].prims.every((p) => !/\bdim\b/.test(p.c)), 'focus never dims a lone image or its caption')
})

test('zoomRuns groups consecutive beats that keep the image into one run each', () => {
  const zoom = (on) => (on ? [{ k: 'photo', e: 'photo', c: 'image zoom', html: '<img>' }] : [])
  const beats = [{ prims: zoom(false) }, { prims: zoom(true) }, { prims: zoom(true) }, { prims: zoom(true) }, { prims: zoom(false) }, { prims: zoom(true) }]
  assert.deepEqual(zoomRuns(beats), [
    { key: 'photo', from: 1, to: 3 },
    { key: 'photo', from: 5, to: 5 },
  ])
})

test('a screen shows one image, and it fills the room beside a narrow column', () => {
  const two = `root = Video("t", [s])\ns = Screen("T", [b])\na = Image("a")\nc = Image("b")\nb = Beat("Hello there.", [a, c])`
  assert.ok(validatePlan(two, 'educational', { images: ['a', 'b'] }).errors.some((e) => e.message.includes('2 images on one screen')))
  const regions = compose(false, ['pic', 'note'], new Map([['pic', 'Image'], ['note', 'Note']]))
  assert.ok(regions.regions[0].w > regions.regions[1].w && regions.of.get('pic') === 0 && regions.of.get('note') === 1)
})

test('a different image on the next screen is a new piece, not the same one changing', () => {
  const two = lay('root = Video("t", [s1, s2])\ns1 = Screen("A", [b1])\ns2 = Screen("B", [b2])\na = Image("file:1", "one")\nc = Image("file:2", "two")\nb1 = Beat("x.", [a])\nb2 = Beat("y.", [c])')
  assert.notEqual(two[0].prims.find((p) => p.c.includes('zoom')).k, two[1].prims.find((p) => p.c.includes('zoom')).k)
})

test('beats without the image get the whole room, not the hole the image left', () => {
  const b = lay('root = Video("t", [s])\ns = Screen("T", [b1, b2])\npic = Image("file:1", "A map")\nn = Note("Hello")\nb1 = Beat("x.", [pic, n])\nb2 = Beat("y.", [n])')
  const note = (i) => b[i].prims.find((p) => p.k === 'n')
  assert.ok(note(0).x > 1000, 'beside the image the note is in the narrow column')
  assert.ok(note(1).x + (note(1).w * (note(1).s ?? 1)) / 2 < 1100 && note(1).x < 700, 'without the image the note takes the middle of the frame')
})

test('an own drawing has no credit line and gives its height to the picture', () => {
  setAssets({ 'diagram:5:1': { src: 'images/1.svg', credit: '', width: 640, height: 300 } })
  const own = image.layout('p', { id: 'diagram:5:1', caption: 'The stack' }, 150, { x: 90, w: 1180, h: 700 })
  assert.equal(own.prims.find((p) => p.k === 'p.credit'), undefined)
  assert.equal(own.prims.find((p) => p.k === 'p').w, 1180, 'wider than tall: bound by its width')
  setAssets({})
})
