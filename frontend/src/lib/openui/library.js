import { h, inject, ref, unref, watch } from 'vue'
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
  AgentReplay,
  Callout,
  Card,
  CardDescription,
  CardHeader,
  CardImage,
  CardTitle,
  Chart,
  ChatMessage,
  CodeBlock,
  CodeDiff,
  CodeWalkthrough,
  CodeWalkthroughStep,
  DescriptionItem,
  DescriptionList,
  Diagram,
  ImageCards,
  ImageParts,
  KeyFigures,
  DiagramArea,
  DiagramArrow,
  DiagramChip,
  DiagramGroup,
  DiagramImage,
  DiagramItem,
  LogoList,
  LogoListItem,
  Markdown,
  Prose,
  SandboxFrame,
  Skeleton,
  StatusText,
  Steps,
  StepsItem,
  Table,
  TableBody,
  TableCaption,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
  TerminalReplay,
  slugify,
} from 'elastic-ui'
import { createParser, useIsStreaming } from '@openuidev/vue-lang'
// The runtime an Artifact's piece runs on, served as a file of its own: only a page with a piece
// loads it, inside the piece's frame.
import sandboxRuntime from 'elastic-ui/sandbox-runtime.js?url'
import { allowedImageUrl, safeLinkUrl } from '../explore-sources.js'
import { buildLibrary, ROOT } from './catalog.js'
import {
  ALLOWED_IMAGES,
  EXPLORE_BUILDING,
  EXPLORE_BUSY,
  EXPLORE_PARTS,
  EXPLORE_PICK,
  EXPLORE_PIECE_REF,
  EXPLORE_SELECTION,
} from './context.js'
import { COLOR_VALUES } from './colors.js'
import { iconFor } from './icons.js'
import { logoFor } from './logos.js'

// The page catalogue drawn with elastic-ui. Every renderer gets the parsed `props` and a
// `renderNode` for its children; both are declared so Vue does not pass them on as attributes.
// Props can be partial while a page streams, so each one reads them defensively.

const declared = ['props', 'renderNode']

function renderer(render) {
  return {
    props: declared,
    setup: (p) => {
      const streaming = useIsStreaming()
      const onPieceError = inject('kolmi:piece-error', null)
      const parts = inject(EXPLORE_PARTS, false)
      const pieceRef = inject(EXPLORE_PIECE_REF, null)
      const selected = inject(EXPLORE_SELECTION, null)
      const busy = inject(EXPLORE_BUSY, null)
      const pick = inject(EXPLORE_PICK, null)
      const building = inject(EXPLORE_BUILDING, null)
      const ctx = parts ? { ref: pieceRef, selected, busy, pick, building } : null
      return () => render(p.props ?? {}, p.renderNode, streaming.value, onPieceError, ctx)
    },
  }
}

// A child component's props, read as data (a session's events, a terminal's entries).
const propsOf = (node) => node?.props ?? {}
const list = (value) => (Array.isArray(value) ? value : [])

const plainText = (value, max = 120) =>
  String(value ?? '')
    .replace(/[*_`~]/g, '')
    .replace(/\s+/g, ' ')
    .trim()
    .slice(0, max)

function partAttrs(ctx, grain, locator, label, extra = {}) {
  if (!ctx) return {}
  const ref = ctx.ref?.value
  const cleanLocator = String(locator ?? '').trim().slice(0, 220)
  const attrs = {
    'data-explore-part': grain,
    'data-explore-locator': cleanLocator,
    'data-explore-label': plainText(label, 120),
  }
  if (extra.text !== undefined) attrs['data-explore-text'] = String(extra.text).replace(/\s+/g, ' ').trim().slice(0, 1600)
  if (extra.href) attrs['data-explore-href'] = extra.href
  const sel = ctx.selected?.value
  if (
    ref &&
    sel &&
    sel.ref === ref &&
    (sel.grain || 'block') === grain &&
    (sel.locator || '') === cleanLocator
  ) {
    attrs['data-explore-selected'] = 'true'
  }
  const work = ctx.busy?.value
  if (
    ref &&
    work &&
    work.ref === ref &&
    (work.grain || 'block') === grain &&
    (work.locator || '') === cleanLocator
  ) {
    attrs['data-explore-busy'] = 'true'
  }
  return attrs
}

function selectedLocator(ctx, grains) {
  const sel = ctx?.selected?.value
  const ref = ctx?.ref?.value
  if (!sel || !ref || sel.ref !== ref) return null
  if (!grains.includes(sel.grain)) return null
  return sel.locator || ''
}

// -- figures ---------------------------------------------------------------------------------

// The figure pieces' props, mapped onto elastic-ui's diagram parts: a colour by its name in the
// palette, an icon by its name in the icon set, a layout only if it is one of the three.
const colorOf = (name) => COLOR_VALUES[name]
const axisOf = (axis) => {
  if (!axis || typeof axis !== 'object') return undefined
  const { title, unit, scale, min, max } = axis
  const number = (v) => (Number.isFinite(Number(v)) && v !== null && v !== '' ? Number(v) : undefined)
  return { title, unit, scale: scale === 'log' ? 'log' : undefined, min: number(min), max: number(max) }
}
const layoutOf = (value) => (value === 'row' || value === 'column' || value === 'grid' ? value : undefined)

// -- cards -----------------------------------------------------------------------------------

// A link to a page of the notes (`/node/12`) goes through the router, so it never reloads the app.
// Its image is a remote https URL drawn lazy with a skeleton until it loads; when the view has an
// allowed-image set (Explore), it must be one of that view's source images.
const CardView = {
  name: 'CardView',
  props: {
    item: { type: Object, default: () => ({}) },
    partAttrs: { type: Object, default: () => ({}) },
  },
  setup(props) {
    const allowed = inject(ALLOWED_IMAGES, null)
    const loaded = ref(false)
    const failed = ref(false)
    watch(
      () => props.item?.image,
      () => {
        loaded.value = false
        failed.value = false
      },
    )
    return () => {
      const { title = '', text, href, image } = props.item ?? {}
      const src = allowedImageUrl(image, unref(allowed))
      // In Explore, a model-written card link is only followed when it is an explicit http(s)
      // URL; anywhere else a path stays an app route and a full URL a normal link.
      const safeHref = allowed != null ? safeLinkUrl(href) : null
      const link =
        allowed != null
          ? safeHref
            ? { href: safeHref }
            : {}
          : href?.startsWith('/')
            ? { to: href }
            : { href: href || undefined }
      const showImage = Boolean(src) && !failed.value
      return h(Card, { size: 'sm', ...link, ...props.partAttrs, class: ['h-full', showImage && 'relative'] }, () => [
        showImage
          ? h(CardImage, {
              src,
              alt: title,
              fade: true,
              class: ['aspect-video', !loaded.value && 'opacity-0'],
              referrerpolicy: 'no-referrer',
              onLoad: () => (loaded.value = true),
              onError: () => (failed.value = true),
            })
          : null,
        showImage && !loaded.value
          ? h(Skeleton, {
              class: 'pointer-events-none absolute inset-x-0 top-0 aspect-video rounded-none',
            })
          : null,
        h(CardHeader, { class: 'gap-1' }, () => [
          h(CardTitle, { as: 'h3' }, () => title),
          text ? h(CardDescription, null, () => text) : null,
        ]),
      ])
    }
  },
}

const ImagePartsView = {
  name: 'ImagePartsView',
  props: {
    item: { type: Object, default: () => ({}) },
    partAttrs: { type: Object, default: () => ({}) },
  },
  setup(props) {
    const allowed = inject(ALLOWED_IMAGES, null)
    return () => {
      const { image, alt = '', parts, caption, credit } = props.item ?? {}
      const src = allowedImageUrl(image, unref(allowed))
      if (!src) return null
      const cleanParts = list(parts)
        .map(propsOf)
        .filter((part) => part.title)
        .map(({ title, text }) => ({ title: String(title), text: text ? String(text) : '' }))
      return h(ImageParts, {
        src,
        alt: String(alt),
        parts: cleanParts,
        caption: caption ? String(caption) : undefined,
        credit: credit ? String(credit) : undefined,
        ...props.partAttrs,
      })
    }
  },
}

const ImageCardsView = {
  name: 'ImageCardsView',
  props: {
    item: { type: Object, default: () => ({}) },
    partAttrs: { type: Object, default: () => ({}) },
  },
  setup(props) {
    const allowed = inject(ALLOWED_IMAGES, null)
    return () => {
      const { items } = props.item ?? {}
      const clean = list(items)
        .map(propsOf)
        .map((item) => {
          const src = allowedImageUrl(item.image, unref(allowed))
          if (!src || !item.title) return null
          return {
            image: src,
            title: String(item.title),
            text: item.text ? String(item.text) : undefined,
            credit: item.credit ? String(item.credit) : undefined,
            alt: item.alt ? String(item.alt) : undefined,
          }
        })
        .filter(Boolean)
      if (!clean.length) return null
      return h(ImageCards, { items: clean, ...props.partAttrs })
    }
  },
}

const cardNode = renderer((props, _rn, _streaming, _err, ctx) => {
  const item = props ?? {}
  return h(CardView, {
    item,
    partAttrs: partAttrs(ctx, 'card', 'card:0', item.title, {
      text: [item.title, item.text].filter(Boolean).join(' — '),
    }),
  })
})

// Line numbers such as "3-5, 9"; anything else (a model pasting the code) lights up what the step adds.
const lineRanges = (value) => (/^\s*\d+(\s*-\s*\d+)?(\s*,\s*\d+(\s*-\s*\d+)?)*\s*$/.test(value ?? '') ? value : undefined)

// -- the renderers ---------------------------------------------------------------------------

export function createRenderers({ html = true } = {}) {
  // A Markdown block that flows in the page's own Prose instead of opening a second article.
  const markdown = (source, className = 'contents') =>
    h(Markdown, { source: source ?? '', html, class: className })

  // A cell's Markdown (`code`, **bold**), in the table's own type rather than an article's.
  const cell = (value) =>
    h(Markdown, { source: String(value ?? ''), html, class: 'text-ui [color:inherit] [&_p]:m-0' })

  return {
    Page: renderer((props, renderNode) => h(Prose, null, () => renderNode(props.blocks ?? []))),

    Heading: renderer(({ text = '', level }) =>
      h(level === 3 ? 'h3' : 'h2', { id: slugify(text) }, text),
    ),

    Text: renderer(({ markdown: source }) => markdown(source)),

    CodeBlock: renderer(({ code = '', language, title }) =>
      h(CodeBlock, { code, language, title }),
    ),

    CodeDiff: renderer(({ before = '', after = '', file }) => h(CodeDiff, { before, after, file })),

    // Each step carries the whole code as it stands then; the file is the walkthrough's, one for all.
    CodeWalkthrough: renderer(({ steps, file }, _rn, _streaming, _err, ctx) => {
      const rows = list(steps).map(propsOf).filter((step) => step.code)
      if (!rows.length) return null
      return h(CodeWalkthrough, { class: 'my-8' }, () =>
        rows.map(({ title, text, code, highlight }, i) =>
          h(
            CodeWalkthroughStep,
            {
              key: i,
              title,
              code,
              highlight: lineRanges(highlight),
              file,
              ...partAttrs(ctx, 'step', `step:${i}`, title || file || `step ${i + 1}`, {
                text: [title, text].filter(Boolean).join(' — '),
              }),
            },
            () => markdown(text),
          ),
        ),
      )
    }),
    WalkthroughStep: renderer(() => null),

    Callout: renderer(({ type = 'note', text, title }) =>
      h(Callout, { type, title }, () => markdown(text)),
    ),

    Steps: renderer(({ items }, renderNode) =>
      h(Steps, { static: true }, () => renderNode(items ?? [])),
    ),

    StepItem: renderer(({ title, text }, _rn, _streaming, _err, ctx) =>
      h(
        StepsItem,
        {
          title,
          ...partAttrs(ctx, 'step', `step:${plainText(title)}`, title, {
            text: [title, text].filter(Boolean).join(' — '),
          }),
        },
        () => markdown(text),
      ),
    ),

    Table: renderer(({ columns, rows, caption }, _rn, _streaming, _err, ctx) => {
      const cols = list(columns)
      if (!cols.length) return null
      return h(Table, null, () => [
        h(TableHeader, null, () =>
          h(
            TableRow,
            { ...partAttrs(ctx, 'row', 'head', 'header', { text: cols.map((name) => plainText(name)).join(' · ') }) },
            () =>
              cols.map((name, i) =>
                h(
                  TableHead,
                  {
                    key: i,
                    ...partAttrs(ctx, 'head', `h:${i}`, plainText(name), { text: String(name ?? '') }),
                  },
                  () => cell(name),
                ),
              ),
          ),
        ),
        h(TableBody, null, () =>
          list(rows).map((row, r) =>
            h(
              TableRow,
              {
                key: r,
                ...partAttrs(ctx, 'row', `r${r}`, `row ${r + 1}`, {
                  text: list(row).map((value) => plainText(value)).join(' · '),
                }),
              },
              () =>
                cols.map((_, i) =>
                  h(
                    TableCell,
                    {
                      key: i,
                      ...partAttrs(ctx, 'cell', `r${r}:c${i}`, plainText(list(row)[i]), {
                        text: String(list(row)[i] ?? ''),
                      }),
                    },
                    () => cell(list(row)[i]),
                  ),
                ),
            ),
          ),
        ),
        caption ? h(TableCaption, null, () => caption) : null,
      ])
    }),

    DescriptionList: renderer(({ items }, renderNode) =>
      h(DescriptionList, { divided: true, class: 'not-prose' }, () => renderNode(items ?? [])),
    ),

    // The term goes in the `#term` slot so its inline Markdown (`code`, **bold**) is drawn, as in a cell.
    DescriptionItem: renderer(({ term, text }, _rn, _streaming, _err, ctx) =>
      h(
        DescriptionItem,
        partAttrs(ctx, 'item', `term:${plainText(term)}`, term, {
          text: [plainText(term), String(text ?? '')].filter(Boolean).join(': '),
        }),
        {
          term: () => cell(term),
          default: () => markdown(text, 'text-fg-secondary [&_p]:m-0'),
        },
      ),
    ),

    Accordion: renderer(({ items }, _rn, _streaming, _err, ctx) =>
      h(Accordion, { type: 'multiple' }, () =>
        list(items).map((item, i) => {
          const { title = '', text } = propsOf(item)
          const attrs = partAttrs(ctx, 'item', `accordion:${i}`, title, {
            text: [title, text].filter(Boolean).join(' — '),
          })
          return h(AccordionItem, { value: String(i), key: i, ...attrs }, () => [
            h(AccordionTrigger, null, () => title),
            h(AccordionContent, null, () => markdown(text)),
          ])
        }),
      ),
    ),
    AccordionItem: renderer(() => null),

    Cards: renderer(({ items }, _rn, _streaming, _err, ctx) =>
      h(
        'div',
        { class: 'not-prose grid gap-4 sm:grid-cols-2' },
        list(items).map((item, index) => {
          const props = propsOf(item)
          return h(CardView, {
            key: index,
            item: props,
            partAttrs: partAttrs(ctx, 'card', `card:${index}`, props.title, {
              text: [props.title, props.text].filter(Boolean).join(' — '),
            }),
          })
        }),
      ),
    ),
    Card: cardNode,

    ImageParts: renderer((props, _rn, _s, _e, ctx) => {
      const item = props ?? {}
      const partsText = list(item.parts).map((part) => propsOf(part).title).filter(Boolean).join(', ')
      return h(ImagePartsView, {
        item,
        partAttrs: partAttrs(ctx, 'figure', 'image-parts', item.alt || item.caption || 'image', {
          text: [item.alt, item.caption, partsText].filter(Boolean).join(' — '),
        }),
      })
    }),
    ImagePart: renderer(() => null),

    ImageCards: renderer((props, _rn, _s, _e, ctx) => {
      const item = props ?? {}
      const titles = list(item.items).map((card) => propsOf(card).title).filter(Boolean).join(', ')
      return h(ImageCardsView, {
        item,
        partAttrs: partAttrs(ctx, 'figure', 'image-cards', titles || 'image cards', {
          text: titles,
        }),
      })
    }),
    ImageCard: renderer(() => null),

    KeyFigures: renderer((props, _rn, _s, _e, ctx) => {
      const items = list(props?.items)
        .map(propsOf)
        .filter((item) => item.value && item.label)
        .map(({ value, label, note }) => ({
          value: String(value),
          label: String(label),
          note: note ? String(note) : undefined,
        }))
      if (!items.length) return null
      return h(KeyFigures, {
        items,
        ...partAttrs(ctx, 'figure', 'key-figures', items.map((item) => item.label).join(', '), {
          text: items.map((item) => `${item.label}: ${item.value}${item.note ? ` — ${item.note}` : ''}`).join('; '),
        }),
      })
    }),
    KeyFigure: renderer(() => null),

    // In the text's colour: the app is grey, and colour only carries meaning (design.md).
    Logos: renderer(({ names }, _rn, _streaming, _err, ctx) =>
      h(LogoList, null, () =>
        list(names).map((name) =>
          h(
            LogoListItem,
            {
              key: String(name),
              icon: logoFor(name),
              mono: true,
              ...partAttrs(ctx, 'logo', `logo:${plainText(name)}`, name, { text: String(name) }),
            },
            () => String(name),
          ),
        ),
      ),
    ),

    TerminalReplay: renderer(({ entries, title }) => {
      const rows = list(entries)
        .map(propsOf)
        .filter((entry) => entry.command)
        .map(({ command, output, comment }) => ({ command, output, comment }))
      return rows.length ? h(TerminalReplay, { entries: rows, title }) : null
    }),
    TerminalEntry: renderer(() => null),

    AgentReplay: renderer(({ events }) => {
      const out = list(events).flatMap((node) => {
        const p = propsOf(node)
        if (node?.typeName === 'AgentPrompt' && p.text) return [{ kind: 'prompt', text: p.text, note: p.note }]
        if (node?.typeName === 'AgentAnswer' && p.text) {
          return [{ kind: 'answer', text: p.text, note: p.note, code: p.code ? { code: p.code } : undefined }]
        }
        if (node?.typeName === 'AgentStep' && p.running) {
          return [
            {
              kind: 'step',
              running: p.running,
              done: p.done || p.running,
              icon: iconFor(p.icon),
              output: p.output,
              note: p.note,
              permission: p.permission,
              asking: p.permission?.startsWith('ask') ? p.running : undefined,
            },
          ]
        }
        return []
      })
      return out.length ? h(AgentReplay, { events: out }) : null
    }),
    AgentPrompt: renderer(() => null),
    AgentStep: renderer(() => null),
    AgentAnswer: renderer(() => null),

    Chat: renderer(({ messages }, _rn, _streaming, _err, ctx) =>
      h(
        'div',
        { class: 'not-prose my-6 flex flex-col gap-6 rounded-[var(--radius-xl)] bg-bg-subtle p-4 sm:p-6' },
        list(messages).map((node, index) => {
          const { role, text } = propsOf(node)
          return h(
            ChatMessage,
            {
              key: index,
              role: role === 'user' ? 'user' : 'assistant',
              ...partAttrs(ctx, 'message', `m:${index}`, role === 'user' ? 'You' : 'Assistant', { text: String(text ?? '') }),
            },
            () => markdown(text, '[&>:first-child]:mt-0 [&>:last-child]:mb-0'),
          )
        }),
      ),
    ),
    ChatMessage: renderer(({ role, text }, _rn, _streaming, _err, ctx) =>
      h(
        ChatMessage,
        {
          role: role === 'user' ? 'user' : 'assistant',
          ...partAttrs(ctx, 'message', 'm:0', role === 'user' ? 'You' : 'Assistant', { text: String(text ?? '') }),
        },
        () => markdown(text, '[&>:first-child]:mt-0 [&>:last-child]:mb-0'),
      ),
    ),

    // The figure pieces, on elastic-ui's diagram parts. A row runs down when it no longer fits and
    // its arrows turn with it; that is the library's, measured from the parts.
    Figure: renderer(({ label = '', parts, layout, caption }, renderNode) =>
      h(Diagram, { label, caption, class: 'rounded-[var(--radius-xl)] bg-bg-subtle p-5 sm:p-6' }, () =>
        h(DiagramGroup, { layout: layoutOf(layout) ?? 'row' }, () => renderNode(parts ?? [])),
      ),
    ),

    Group: renderer(({ parts, layout }, renderNode) =>
      h(DiagramGroup, { layout: layoutOf(layout) ?? 'column' }, () => renderNode(parts ?? [])),
    ),

    Area: renderer(({ title = '', parts, color, icon, note, layout }, renderNode, _s, _e, ctx) =>
      h(
        DiagramArea,
        {
          title,
          icon: iconFor(icon),
          color: colorOf(color),
          note,
          layout: layoutOf(layout),
          ...partAttrs(ctx, 'node', `area:${plainText(title)}`, title, {
            text: [title, note].filter(Boolean).join(' — '),
          }),
        },
        list(parts).length ? () => renderNode(parts) : undefined,
      ),
    ),

    Chip: renderer(({ text = '', color, icon, note }, _rn, _s, _e, ctx) =>
      h(
        DiagramChip,
        {
          icon: iconFor(icon),
          color: colorOf(color),
          note,
          ...partAttrs(ctx, 'node', `chip:${plainText(text)}`, text, {
            text: [text, note].filter(Boolean).join(' — '),
          }),
        },
        () => text,
      ),
    ),

    Label: renderer(({ text = '', icon, color }, _rn, _s, _e, ctx) =>
      h(
        DiagramItem,
        {
          icon: iconFor(icon),
          color: colorOf(color),
          ...partAttrs(ctx, 'node', `label:${plainText(text)}`, text, { text }),
        },
        () => text,
      ),
    ),

    Arrow: renderer(({ label, both }, _rn, _s, _e, ctx) =>
      h(DiagramArrow, {
        label,
        both: !!both,
        ...partAttrs(ctx, 'arrow', `arrow:${plainText(label) || 'arrow'}`, label || 'arrow', { text: label || 'arrow' }),
      }),
    ),

    // Drawn as an image by the library, so the SVG cannot run scripts or reach the page. A page
    // written before briefs carried the SVG as its second argument. While the drawing is still
    // being built from its brief, a placeholder holds its place.
    Diagram: renderer(({ label = '', brief = '', caption, svg }, _rn, _streaming, _err, ctx) => {
      const source = svg || (brief.trim().startsWith('<svg') ? brief : '')
      if (!/<\/svg>\s*$/i.test(source)) return visualPlaceholder(label)
      return h(
        Diagram,
        {
          label,
          caption,
          ...partAttrs(ctx, 'diagram', 'diagram', label, { text: label }),
          class: 'rounded-[var(--radius-xl)] bg-bg-subtle p-4 sm:p-5',
        },
        () => h(DiagramImage, { svg: source }),
      )
    }),

    // Values on real axes, the library's Chart. The axes keep only what the catalogue offers.
    Chart: renderer(({ label = '', series, variant, x, y, caption }, _rn, _streaming, _err, ctx) => {
      const drawn = list(series)
        .map(propsOf)
        .map(({ name = '', points, color }) => ({
          name,
          color: colorOf(color),
          points: list(points).filter((p) => p && p.x != null && Number.isFinite(Number(p.y))).map((p) => ({ x: p.x, y: Number(p.y), label: p.label || undefined })),
        }))
        .filter((one) => one.points.length)
      if (!drawn.length) return null
      return h(Chart, {
        label,
        caption,
        series: drawn,
        variant: ['line', 'bars', 'points'].includes(variant) ? variant : 'line',
        x: axisOf(x),
        y: axisOf(y),
        picked: selectedLocator(ctx, ['bar', 'point', 'position']),
        onPick: (detail, event) => ctx?.pick?.({ ...detail, event }),
        ...(ctx ? { 'data-explore-chart': '' } : {}),
        class: 'not-prose my-8',
      })
    }),
    ChartSeries: renderer(() => null),

    // An interactive piece in the library's sandboxed frame: no way to the app or the network, the
    // theme's tokens, and as tall as what it holds. `height` is only where it starts. A piece made
    // of the library's parts (a Vue component, from <template>) runs on the sandbox runtime; a page
    // written before it carries a whole HTML document, in that slot or, older, in the brief's.
    // While the server builds the component from its brief, a placeholder shows its title and shape.
    Artifact: renderer(({ title = '', brief = '', height, piece }, _, streaming, onPieceError, ctx) => {
      const common = { label: title, height: Number(height) > 0 ? Number(height) : undefined, bare: true, onError: onPieceError }
      if (hasPiece(piece)) return h(PieceFrame, { ...common, piece, runtime: sandboxRuntime })
      const html = !/^\s*<template[\s>]/i.test(piece ?? '') ? piece || (/^\s*<(!doctype|html)/i.test(brief) ? brief : '') : ''
      if (html && (!streaming || /<\/(html|body|script|div)>\s*$/i.test(html))) return h(SandboxFrame, { ...common, html })
      // It holds the piece's own height while it is built, so nothing below jumps.
      return streaming || ctx?.building?.value ? visualPlaceholder(title, true, common.height || 320) : null
    }),
  }
}

export const renderers = createRenderers()

// A piece that fails as it runs goes from the page instead of showing its error; whoever is
// listening (a page that asks for it to be redrawn) is told.
const PieceFrame = {
  inheritAttrs: false,
  setup(_, { attrs }) {
    const broken = ref(false)
    const onError = (message) => {
      broken.value = true
      attrs.onError?.(message)
    }
    return () => (broken.value ? null : h(SandboxFrame, { ...attrs, onError }))
  },
}

const hasPiece = (piece) =>
  /^\s*<template[\s>]/i.test(piece ?? '') &&
  /<\/template>/i.test(piece) &&
  (!/<script[\s>]/i.test(piece) || /<\/script>/i.test(piece)) &&
  (!/<style[\s>]/i.test(piece) || /<\/style>\s*$/i.test(piece))

function visualPlaceholder(title, controls = false, minHeight) {
  return h(
    'div',
    {
      'aria-busy': 'true',
      style: minHeight ? { minHeight: `${minHeight}px` } : undefined,
      class: 'flex flex-col gap-3 rounded-[var(--radius-xl)] bg-bg-subtle p-5 sm:p-6 [--skeleton-bg:var(--color-border)]',
    },
    [
      title
        ? h(StatusText, { text: title, working: true, class: 'text-label font-medium text-fg-secondary' })
        : h(Skeleton, { class: 'h-4 w-2/5' }),
      controls
        ? h('div', { class: 'flex gap-2' }, [
            h(Skeleton, { class: 'h-8 w-24 rounded-[var(--radius-md)]' }),
            h(Skeleton, { class: 'h-8 w-24 rounded-[var(--radius-md)]' }),
          ])
        : null,
      h(Skeleton, { class: 'h-36 w-full rounded-[var(--radius-md)]' }),
    ],
  )
}

export const pageLibrary = buildLibrary(renderers)
// A course's `openui` blocks: the course catalogue, drawn by the same renderers.
export const courseLibrary = buildLibrary(renderers, { course: true })

const parser = createParser(pageLibrary.toJSONSchema(), ROOT)

/**
 * Whether `source` is a page the renderer can draw: it parses, and its root is a Page.
 * The parser never throws and renders what it can, so a source with no usable root is
 * what counts as a failure here, and the page falls back to its Markdown.
 */
export function canRender(source) {
  if (!source?.trim()) return false
  try {
    const result = parser.parse(source)
    return result?.root?.typeName === ROOT
  } catch {
    return false
  }
}
