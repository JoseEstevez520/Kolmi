import { z } from 'zod'
import { createLibrary, defineComponent } from '@openuidev/vue-lang'
import { COLORS } from './colors.js'

// The page catalogue: what the web agent may write in OpenUI Lang (see docs/page-format.md).
// The schemas and descriptions live here, with no renderers, so the same catalogue builds the
// app's library (library.js, onto elastic-ui) and the one the prompt is generated from
// (prompt.js, which the CLI loads in Node). Argument order is the order of the keys below.
//
// Each component mirrors an elastic-ui part, its props simplified, and its description says
// when to reach for it. The figure pieces (Figure, Group, Area, Chip, Label, Arrow) are the
// library's diagram classes, so a model can compose the boxes-with-tints drawings the class
// site draws by hand. A Chart's data is written by the page model itself. Diagram and Artifact
// are written as a brief, and a stronger model draws them after the page is written
// (backend/app/agents/web.py): an SVG, and a small Vue piece made of the library's parts.

export const ROOT = 'Page'
// The root of a chat answer: a smaller catalogue (see CHAT_BLOCKS), same renderers.
export const CHAT_ROOT = 'Answer'

const DESCRIPTIONS = {
  Answer:
    'The whole chat answer: its blocks, top to bottom. Always the root. Short: lead with the answer in a Text, add a visual only when it says it better than a sentence.',
  Sources:
    'The pages the answer is drawn from, by id (the ids you were given). The app loads each title and links it, so never copy a title or content. Last block, only when pages were used.',
  Proposal:
    'A change you propose, by the id of the proposal you just created with a tool. The app draws it with Confirm and Cancel; the person decides. Never describe the change in prose as well.',
  Page: 'The whole page: its blocks, top to bottom, in one column. Always the root.',
  Heading:
    'A section heading. The page title is shown already, so level 2 for sections and 3 for subsections. Prefer role headings that say what kind of section it is.',
  Text: 'Running text in Markdown: paragraphs, short lists (up to 5 points), **bold**, `inline code` and links. No headings, no code fences and no tables here.',
  CodeBlock:
    'Code that simply is: a file, a command, a folder tree. Name it by its file (title) when it is one. Paste the real code; never describe code in prose. Long code that is only read goes here too, not in a CodeWalkthrough.',
  CodeDiff:
    'A change to a file: the code before and after, played as an edit. Use it instead of two CodeBlocks when the point is what changed.',
  WalkthroughStep:
    'One step of a CodeWalkthrough: a short title, what it explains in Markdown, the whole code as it stands at this step (not only what changes), and the line numbers it is about ("4-7"), left out to light up the lines it adds.',
  CodeWalkthrough:
    'Code built or read step by step: the reader scrolls the steps while the code stays beside them and each step lights up its lines. For a file that grows (a route, then a second one) or a short piece explained line by line. 2 to 5 steps.',
  Callout:
    'An aside set apart from the text: note, tip, important, warning or caution, one kind per thing. Its text is Markdown. Never two in a row, and never for the main idea.',
  StepItem: 'One step: a short title and its explanation in Markdown.',
  Steps:
    'Numbered steps for a procedure the reader follows in order (install, configure, run). For code that grows step by step, use CodeWalkthrough; for commands and their output, TerminalReplay.',
  Table:
    'A comparison or structured facts: column headers and rows of short cells (Markdown inline: `code`, **bold**). Use it whenever two or more things are compared on the same points.',
  DescriptionItem: 'One term and what it is, in a sentence (Markdown).',
  DescriptionList:
    'Terms and their one-sentence definitions, or a record of key and value (G: groupId, A: artifactId). Only for terms the page uses; never a loose glossary.',
  AccordionItem: 'One folded section: its title and its content in Markdown.',
  Accordion:
    'Secondary detail that not everyone needs, folded away (special cases, troubleshooting, long reference). Nothing essential goes here: the page must make sense with every section closed.',
  Card: 'One card: a title, an optional line, an optional link (the whole card opens it) and an optional image URL.',
  Cards:
    'A grid of cards for related things side by side: pages to go to, tools, or the references the page comes from (a book, a talk, a project), each a card with its link. Two columns, one on a phone.',
  ImagePart:
    'One clickable part of an ImageParts picture: a short title and one sentence shown when the part is selected.',
  ImageParts:
    'A real image with its parts listed as buttons under it (no markers are placed on the picture), one sentence open at a time, with caption and credit. Use it for the main real image when it has parts worth explaining; the image must be one of the view\'s source images.',
  KeyFigure:
    'One key figure: a value, its label and an optional one-line note. Use real numbers from the brief or sources only.',
  KeyFigures:
    'A short row of key figures (2 to 4) in flat tonal tiles: real numbers from the brief or sources with their labels.',
  ImageCard:
    'One real image card: image, title, optional line, credit and optional alt text. The image must be one of the view\'s source images.',
  ImageCards:
    'A grid of real image cards (2 or 3) for the other real images in the view, with titles, lines and credits.',
  Logos:
    'A row of technology or brand names with their logos, to name a stack without spending text (Java, Spring Boot, Vue, Docker...). Names only; the logos are looked up.',
  TerminalEntry: 'One command: what is typed, what it printed, and an optional comment saying what it is for.',
  TerminalReplay:
    'A terminal session played back: the commands typed, one after another, with their output. For a short sequence the reader will type and what it prints. A single command with no output is a CodeBlock instead.',
  AgentPrompt: 'What the person asks the agent, with an optional note on what to notice.',
  AgentStep:
    'Something the agent does on its way (search, read, run, edit): the line while it runs, the line once done, an optional icon, what it printed, a note, and whether it had to ask permission.',
  AgentAnswer: "The agent's answer, with optional code it hands over and a note.",
  AgentReplay:
    'A session with an AI agent, played back step by step (what it is asked, what it reads and runs, what it answers), with a short note for each moment. The way to show how an agent works, rather than drawing it or describing it. One idea per session; say in the text that it is an example.',
  ChatMessage: 'One message: who sends it (user or assistant) and its text in Markdown.',
  Chat: 'A short chat exchange, shown as a chat: to show what asking an assistant looks like. For an agent that acts, use AgentReplay.',
  Chip: 'A tinted part of a figure: a short name, an optional icon and an optional quieter note after it.',
  Label: 'A plain line in a figure, no tint: an icon and a short text, as one item of a list inside an Area. Its colour, if any, is for the text and icon (green/amber/red for yes/ask/no).',
  Arrow: 'A connector between the parts before and after it: an arrow that points along the layout (down on a phone), with an optional word on it ("calls").',
  Area: 'A larger tinted group with a title: a concept that holds others (Chips and Labels), as the harness round a model. Never an Area inside an Area.',
  Group: 'Lays out parts in a row, a column or a grid inside a Figure, with no tint of its own: two Areas stacked at the end of a row, or four Areas in a grid. A row turns into a column on a phone.',
  Figure:
    'A drawing composed from tinted parts, for pieces that fit together or a flow: Areas, Chips, Labels and Arrows laid out in a row, a column or a grid, on a soft background. The label says in words what it shows. The way to draw most ideas; one colour per concept, the same in the whole page.',
  ChartSeries: 'One series of a Chart: its name, its points ({x, y, label?}) and, only when it is the same concept elsewhere on the page, a colour.',
  Chart:
    'Real numbers on real axes: a line for something that changes along x, bars to compare categories, points for two measures of the same things (cost against score). Write the data from the notes, never invented. One series stays grey; several get a legend. Label only the points the text talks about. One y axis: two units are two charts. The label says what it shows and its conclusion.',
  Diagram:
    'A drawing neither the Figure pieces nor a Chart can make: a curve that only shows a shape, a timeline, a cycle. A chart of values is a Chart, not a Diagram. Write a brief, not the drawing: a drawing model makes the SVG from it. Leave `svg` out.',
  Artifact:
    'An interactive piece, for an idea that is understood better by touching or seeing it live than by reading it (compare behaviours, a simulation, a calculator, one thing shown in several forms, a sheet that changes all its parts at once). Write a brief, not the code: a model builds it, from the library\'s parts or with its own. Leave `piece` out.',
}

// Explore's generated pieces (backend/app/explore/generated.py): the app builds them from what a
// tool returned after the view is written, so they are in Explore's library and the backend's
// check but never in the page prompt the view writer reads.
export const EXPLORE_ONLY = ['Voices', 'Said', 'Narration']
const EXPLORE_DESCRIPTIONS = {
  Said: 'One thing a person wrote, exactly as they wrote it, with who, where and the link to the original.',
  Voices:
    'What people said about the subject: their own words, with the link to each original, from a forum, a comment thread or a video. Never reworded.',
  Narration:
    'A generated illustration with a spoken narration over it: the picture, an audio file and the text it speaks, which lights up word by word as it plays.',
}

const color = z
  .enum(COLORS)
  .optional()
  .describe('One colour per concept, the same in the whole page. green/amber/red only for yes/with conditions/no')
const icon = z.string().optional().describe('An icon name from the icon set')
const layout = z.enum(['row', 'column', 'grid']).optional()

// The course catalogue: the parts a course's `openui` blocks may use, the ones a lesson needs
// again and again (text, code, a table, a drawing with tinted parts, a chart, a terminal), and a
// Diagram and an Artifact, drawn from a brief, for whatever none of them can show. A course's exercises and scenes are blocks of its
// own screen format, drawn with the library's learning parts, so they are not here.
export const COURSE_BLOCKS = [
  'Heading', 'Text', 'CodeBlock', 'CodeDiff', 'CodeWalkthrough', 'Callout', 'Table',
  'DescriptionList', 'TerminalReplay', 'Figure', 'Chart', 'Diagram', 'Artifact',
]

/**
 * Build the catalogue's library with a renderer for each component, by name: the page's (the
 * default), the chat's (`chat`) or a course's (`course`).
 */
export function buildLibrary(renderers, { chat = false, course = false, explore = false } = {}) {
  const component = (name, props) =>
    defineComponent({
      name,
      props,
      description: DESCRIPTIONS[name] ?? EXPLORE_DESCRIPTIONS[name],
      component: renderers[name],
    })

  const Heading = component(
    'Heading',
    z.object({
      text: z.string().describe('The heading text'),
      level: z.union([z.literal(2), z.literal(3)]).optional().describe('2 (default) or 3'),
    }),
  )

  const Text = component(
    'Text',
    z.object({ markdown: z.string().describe('Markdown for one or more paragraphs or lists') }),
  )

  const CodeBlock = component(
    'CodeBlock',
    z.object({
      code: z.string().describe('The code, exactly as it should be copied'),
      language: z.string().optional().describe('Language, such as "bash" or "java"'),
      title: z.string().optional().describe('The file it belongs to, such as "main.py"'),
    }),
  )

  const CodeDiff = component(
    'CodeDiff',
    z.object({
      before: z.string().describe('The code before the change'),
      after: z.string().describe('The same code after it'),
      file: z.string().optional().describe('The file changed'),
    }),
  )

  const WalkthroughStep = component(
    'WalkthroughStep',
    z.object({
      title: z.string(),
      text: z.string().describe('Markdown: what this step does and why, in a sentence or two'),
      code: z.string().describe('The whole code at this step, exactly as it should be copied'),
      highlight: z.string().optional().describe('Line numbers, not code: the lines this step is about, such as "3-5" or "2, 7-9". Leave it out to light up the lines the step adds'),
    }),
  )
  const CodeWalkthrough = component(
    'CodeWalkthrough',
    z.object({
      steps: z.array(WalkthroughStep.ref),
      file: z.string().optional().describe('The file it is, such as "ProductController.java"'),
    }),
  )

  const Callout = component(
    'Callout',
    z.object({
      type: z.enum(['note', 'tip', 'important', 'warning', 'caution']),
      text: z.string().describe('Markdown'),
      title: z.string().optional().describe('Defaults to the type name'),
    }),
  )

  const StepItem = component(
    'StepItem',
    z.object({ title: z.string(), text: z.string().describe('Markdown') }),
  )
  const Steps = component('Steps', z.object({ items: z.array(StepItem.ref) }))

  const Table = component(
    'Table',
    z.object({
      columns: z.array(z.string()).describe('The header of each column'),
      rows: z.array(z.array(z.string())).describe('Each row, one short cell per column'),
      caption: z.string().optional(),
    }),
  )

  const DescriptionItem = component(
    'DescriptionItem',
    z.object({ term: z.string(), text: z.string().describe('Markdown, one sentence') }),
  )
  const DescriptionList = component(
    'DescriptionList',
    z.object({ items: z.array(DescriptionItem.ref) }),
  )

  const AccordionItem = component(
    'AccordionItem',
    z.object({ title: z.string(), text: z.string().describe('Markdown') }),
  )
  const Accordion = component('Accordion', z.object({ items: z.array(AccordionItem.ref) }))

  const Card = component(
    'Card',
    z.object({
      title: z.string(),
      text: z.string().optional().describe('One line'),
      href: z.string().optional().describe('A full URL; the whole card is the link'),
      image: z.string().optional().describe('An image URL, only one given in the notes'),
    }),
  )
  const Cards = component('Cards', z.object({ items: z.array(Card.ref) }))

  const ImagePart = component(
    'ImagePart',
    z.object({
      title: z.string(),
      text: z.string().describe('One sentence shown when the part is selected'),
    }),
  )
  const ImageParts = component(
    'ImageParts',
    z.object({
      image: z.string().describe('A real image URL, only one given in the sources'),
      alt: z.string().describe('What the image shows, in words'),
      parts: z.array(ImagePart.ref).describe('Clickable parts listed under the image; never place markers on the picture'),
      caption: z.string().optional().describe('A short caption under the image'),
      credit: z.string().optional().describe('Author and licence, from the source'),
    }),
  )
  const KeyFigure = component(
    'KeyFigure',
    z.object({
      value: z.string().describe('The figure as written, e.g. "20 nm"'),
      label: z.string().describe('What it measures'),
      note: z.string().optional().describe('One short line under it'),
    }),
  )
  const KeyFigures = component('KeyFigures', z.object({ items: z.array(KeyFigure.ref) }))
  const ImageCard = component(
    'ImageCard',
    z.object({
      image: z.string().describe('A real image URL, only one given in the sources'),
      title: z.string(),
      text: z.string().optional().describe('One line under the title'),
      credit: z.string().optional().describe('Author and licence, from the source'),
      alt: z.string().optional().describe('What the image shows, for screen readers'),
    }),
  )
  const ImageCards = component('ImageCards', z.object({ items: z.array(ImageCard.ref) }))

  const Logos = component(
    'Logos',
    z.object({ names: z.array(z.string()).describe('Technology names, such as "Spring Boot"') }),
  )

  const TerminalEntry = component(
    'TerminalEntry',
    z.object({
      command: z.string().describe('What is typed, without the prompt'),
      output: z.string().optional().describe('What it printed; ✔ or ✖ at a line start reads as passed or failed'),
      comment: z.string().optional().describe('What the command is for'),
    }),
  )
  const TerminalReplay = component(
    'TerminalReplay',
    z.object({
      entries: z.array(TerminalEntry.ref),
      title: z.string().optional().describe('Where it runs, such as "~/shop"'),
    }),
  )

  const note = z.string().optional().describe('What to notice at this moment, in one sentence')
  const AgentPrompt = component('AgentPrompt', z.object({ text: z.string(), note }))
  const AgentStep = component(
    'AgentStep',
    z.object({
      running: z.string().describe('While it runs: "Reading Shop.java"'),
      done: z.string().describe('Once done: "Read Shop.java"'),
      icon,
      output: z.string().optional().describe('What it printed or found'),
      note,
      permission: z
        .enum(['ask-allow', 'ask-deny', 'deny'])
        .optional()
        .describe('It stopped to ask and was allowed or denied, or was refused outright'),
    }),
  )
  const AgentAnswer = component(
    'AgentAnswer',
    z.object({
      text: z.string(),
      code: z.string().optional().describe('Code the answer hands over'),
      note,
    }),
  )
  const AgentReplay = component(
    'AgentReplay',
    z.object({ events: z.array(z.union([AgentPrompt.ref, AgentStep.ref, AgentAnswer.ref])) }),
  )

  const ChatMessage = component(
    'ChatMessage',
    z.object({ role: z.enum(['user', 'assistant']), text: z.string().describe('Markdown') }),
  )
  const Chat = component('Chat', z.object({ messages: z.array(ChatMessage.ref) }))

  // The figure pieces.
  const Chip = component(
    'Chip',
    z.object({
      text: z.string(),
      color,
      icon,
      note: z.string().optional().describe('A quieter word or two after the name'),
    }),
  )
  const Label = component(
    'Label',
    z.object({ text: z.string(), icon, color }),
  )
  const Arrow = component(
    'Arrow',
    z.object({
      label: z.string().optional().describe('A word on the arrow, such as "calls"'),
      both: z.boolean().optional().describe('Both ways (⇄)'),
    }),
  )
  const Area = component(
    'Area',
    z.object({
      title: z.string(),
      parts: z.array(z.union([Chip.ref, Label.ref, Arrow.ref])),
      color,
      icon,
      note: z.string().optional().describe('One short sentence under the parts'),
      layout: layout.describe('How its parts are laid out; column by default'),
    }),
  )
  const Group = component(
    'Group',
    z.object({ parts: z.array(z.union([Area.ref, Chip.ref, Label.ref, Arrow.ref])), layout }),
  )
  const Figure = component(
    'Figure',
    z.object({
      label: z.string().describe('What the figure shows, in words, for screen readers'),
      parts: z.array(z.union([Area.ref, Chip.ref, Label.ref, Arrow.ref, Group.ref])),
      layout: layout.describe('row (default; a column on a phone), column or grid'),
      caption: z.string().optional(),
    }),
  )

  const axis = z
    .object({
      title: z.string().optional().describe('What the axis measures: "Cost per task"'),
      unit: z.string().optional().describe('Its unit: "USD", "%"'),
      scale: z.enum(['linear', 'log']).optional().describe('log when the values span several orders of magnitude'),
      min: z.number().optional(),
      max: z.number().optional(),
    })
    .optional()
  const ChartSeries = component(
    'ChartSeries',
    z.object({
      name: z.string(),
      points: z
        .array(
          z.object({
            x: z.union([z.number(), z.string()]).describe('A number, or a category name for bars'),
            y: z.number(),
            label: z.string().optional().describe('A name written by the point, only for those the text talks about'),
          }),
        )
        .describe('The values, as {x, y, label?}'),
      color,
    }),
  )
  const Chart = component(
    'Chart',
    z.object({
      label: z.string().describe('What it shows and its conclusion, as a sentence'),
      series: z.array(ChartSeries.ref),
      variant: z.enum(['line', 'bars', 'points']).optional().describe('line (default), bars or points'),
      x: axis.describe('The x axis: {title, unit, scale, min, max}; left out for bars'),
      y: axis.describe('The y axis: {title, unit, scale, min, max}'),
      caption: z.string().optional().describe('The source and date of the data'),
    }),
  )

  const Diagram = component(
    'Diagram',
    z.object({
      label: z.string().describe('What the drawing shows, in words'),
      brief: z
        .string()
        .describe('For the drawing model: what to draw, its parts and labels, the colour of each concept, and the one thing to notice'),
      caption: z.string().optional(),
      svg: z.string().optional().describe('Leave out: filled in by the drawing model'),
    }),
  )

  const Artifact = component(
    'Artifact',
    z.object({
      title: z.string().describe('What it is, for screen readers'),
      brief: z
        .string()
        .describe('For the coding model: what the piece shows, what the reader can do with it, its parts and colours, and what it should make obvious'),
      height: z.number().optional().describe('Its height in pixels while it loads; it then takes the height of what it holds'),
      piece: z.string().optional().describe('Leave out: filled in by the coding model'),
    }),
  )

  // Only Explore's library has these; every other catalogue is exactly as it was.
  const Said = explore
    ? component(
        'Said',
        z.object({
          text: z.string().describe("The person's own words, unchanged"),
          who: z.string().describe('Their handle or name'),
          href: z.string().describe('The link to the original'),
          where: z.string().optional().describe('Where it was said, such as "Reddit · r/piano"'),
          score: z.number().optional().describe('Points or likes it had'),
        }),
      )
    : null
  const Voices = explore
    ? component(
        'Voices',
        z.object({
          label: z.string().describe('What these voices are about'),
          said: z.array(Said.ref),
          caption: z.string().optional().describe('Where they were found'),
        }),
      )
    : null
  const Narration = explore
    ? component(
        'Narration',
        z.object({
          label: z.string().describe('What the picture shows'),
          image: z.string().describe('The generated picture'),
          audio: z.string().describe('The spoken narration'),
          text: z.string().describe('What the narration says'),
          words: z
            .array(z.object({ t: z.string(), s: z.number(), e: z.number() }))
            .optional()
            .describe('Each word with its start and end second; filled in by the app'),
          credit: z.string().optional().describe('What made it'),
        }),
      )
    : null
  const exploreBlocks = explore ? [Voices.ref, Narration.ref] : []

  const Block = z.union([
    Heading.ref,
    Text.ref,
    CodeBlock.ref,
    CodeDiff.ref,
    CodeWalkthrough.ref,
    Callout.ref,
    Steps.ref,
    Table.ref,
    DescriptionList.ref,
    Accordion.ref,
    Cards.ref,
    ImageParts.ref,
    ImageCards.ref,
    KeyFigures.ref,
    Logos.ref,
    TerminalReplay.ref,
    AgentReplay.ref,
    Chat.ref,
    Figure.ref,
    Chart.ref,
    Diagram.ref,
    Artifact.ref,
    ...exploreBlocks,
  ])

  const Page = component('Page', z.object({ blocks: z.array(Block) }))

  if (course) {
    const parts = { Heading, Text, CodeBlock, CodeDiff, CodeWalkthrough, Callout, Table, DescriptionList, TerminalReplay, Figure, Chart, Diagram, Artifact }
    const CoursePage = component('Page', z.object({ blocks: z.array(z.union(COURSE_BLOCKS.map((n) => parts[n].ref))) }))
    return createLibrary({
      root: ROOT,
      components: [
        CoursePage, Heading, Text, CodeBlock, CodeDiff, CodeWalkthrough, WalkthroughStep, Callout, Table,
        DescriptionList, DescriptionItem, TerminalReplay, TerminalEntry, Figure, Group, Area, Chip, Label,
        Arrow, Chart, ChartSeries, Diagram, Artifact,
      ],
    })
  }

  // The answer catalogue also serves notes, whose Artifact briefs are drawn after streaming.
  const Sources = component(
    'Sources',
    z.object({ ids: z.array(z.number()).describe('The ids of the pages the answer comes from') }),
  )
  const Proposal = component(
    'Proposal',
    z.object({ id: z.union([z.string(), z.number()]).describe('The id of the proposal a tool returned') }),
  )
  const ChatBlock = z.union([
    Text.ref,
    CodeBlock.ref,
    CodeDiff.ref,
    Callout.ref,
    Steps.ref,
    Table.ref,
    DescriptionList.ref,
    Accordion.ref,
    Cards.ref,
    Chart.ref,
    Figure.ref,
    Artifact.ref,
    Sources.ref,
    Proposal.ref,
  ])
  const Answer = component('Answer', z.object({ blocks: z.array(ChatBlock) }))

  if (chat) {
    return createLibrary({
      root: CHAT_ROOT,
      components: [
        Answer, Text, CodeBlock, CodeDiff, Callout, Steps, StepItem, Table, DescriptionList,
        DescriptionItem, Accordion, AccordionItem, Cards, Card, Chart, ChartSeries, Figure, Group,
        Area, Chip, Label, Arrow, Artifact, Sources, Proposal,
      ],
    })
  }

  return createLibrary({
    root: ROOT,
    components: [
      Page,
      Heading,
      Text,
      CodeBlock,
      CodeDiff,
      CodeWalkthrough,
      WalkthroughStep,
      Callout,
      Steps,
      StepItem,
      Table,
      DescriptionList,
      DescriptionItem,
      Accordion,
      AccordionItem,
      Cards,
      Card,
      ImageParts,
      ImagePart,
      ImageCards,
      ImageCard,
      KeyFigures,
      KeyFigure,
      Logos,
      TerminalReplay,
      TerminalEntry,
      AgentReplay,
      AgentPrompt,
      AgentStep,
      AgentAnswer,
      Chat,
      ChatMessage,
      Figure,
      Group,
      Area,
      Chip,
      Label,
      Arrow,
      Chart,
      ChartSeries,
      Diagram,
      Artifact,
      ...(explore ? [Voices, Said, Narration] : []),
    ],
  })
}

// How the web agent should write a page; the CLI picks it up with the library.
export { promptOptions } from './prompt-options.js'
