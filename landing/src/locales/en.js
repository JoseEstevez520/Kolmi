// The landing's texts in English. They follow the README section by section: a change to one
// goes into the other (and into es.js) in the same commit. `**bold**` and `code` in backticks
// are drawn by RichText.

const repo = 'https://github.com/JoseEstevez520/Kolmi'
const blob = `${repo}/blob/main`

export default {
  meta: {
    title: 'Kolmi · Learn as a hive',
    imageAlt: 'The Kolmi logo with its name, on the honey gradient, with the slogan Learn as a hive.',
    description:
      'Kolmi is where a class keeps its notes together: everyone leaves theirs, and every night an AI turns them into shared pages the class can read and ask questions of.',
  },

  nav: {
    label: 'Sections',
    how: 'How it works',
    chat: 'Chat',
    ai: 'Your AI',
    code: 'Code',
    switchLocale: 'Leer en español',
  },

  hive: {
    join: 'Overnight, Kolmi turns them into one page',
    label: 'Loose notes from two students, and the page of the class written from all of them',
    notes: [
      { by: 'Ana', text: 'github actions runs the tests on every push' },
      { by: 'Leo', text: 'if they pass → docker image to the registry' },
      { by: 'Ana', text: 'the server pulls it from there' },
      { by: 'Leo', text: 'tests fail = nothing deployed. rollback = old image' },
    ],
    artifact: {
      tag: 'Artifact',
      title: 'Try the pipeline',
      toggle: ['Tests pass', 'Tests fail'],
      steps: ['push', 'tests', 'build', 'registry', 'deploy'],
      ok: 'Deployed: the server runs the new image.',
      stop: 'Stopped at the tests: nothing is deployed.',
    },
    page: {
      title: 'CI/CD with GitHub Actions and Docker',
      line: 'Every push runs the tests, builds a Docker image and pushes it to a registry, where the server pulls it from.',
      steps: ['git push', 'GitHub Actions', 'registry', 'server'],
      points: ['If the tests fail, nothing is deployed.', 'Rollback: deploy the previous image.'],
      foot: 'From 4 notes by Ana and Leo · last night',
    },
  },

  hero: {
    slogan: 'Learn as a hive.',
    lead: 'The class’s notes in one place, and an AI that writes them with you.',
    scope: 'For one class, self-hosted.',
    primary: 'Bring it to your class',
  },

  demo: {
    label: 'Two loose notes about CI/CD, and the shared page Kolmi wrote from them',
    notes: [
      'ci/cd: every time i push, github actions runs the tests on its own. if they pass it builds the docker image. its all in a yaml file inside .github/workflows',
      'after the build the image goes to a registry and the server pulls it from there. if the tests fail nothing gets deployed. to rollback you just deploy the previous image',
    ],
    noteDate: 'Last night',
    noteStatus: 'In the notes',
    page: {
      title: 'CI/CD with GitHub Actions and Docker',
      intro:
        'CI/CD automates what you used to do by hand after each change. Every push triggers **GitHub Actions**: it runs the tests, builds a **Docker image** and pushes it to a **registry**, where the server pulls it from.',
      diagramLabel:
        'A git push triggers GitHub Actions, which runs the tests, builds the Docker image and pushes it to a registry; the server pulls the image from there',
      push: 'git push',
      triggers: 'triggers',
      actions: 'GitHub Actions',
      actionsNote: 'runs the automated jobs',
      tests: 'tests',
      build: 'docker build',
      pushImage: 'docker push',
      registry: 'registry',
      pulls: 'pulls',
      server: 'server pulls image',
      conclusion: 'The whole path runs by itself after each push.',
    },
    caption: 'Two loose notes in, one page out. This one is a real run of the nightly pass.',
  },

  what: {
    title: 'What is Kolmi?',
    body: [
      'Every class ends up with the same mess. The notes sit in chats, personal drives and photos of the whiteboard.\n\nTwo people wrote the same thing down differently, nobody knows which version is right, and what you need before the exam is in someone else’s notebook.',
      'In Kolmi everyone leaves what they have, in their own words and in no particular format. Each night the hive reads what is new and judges every note: it joins it with what the class already has, strips names and private data and drops what adds nothing. What is left becomes the class’s pages, laid out like a study guide, with a diagram where an idea has parts and a table or chart where the numbers matter. The raw note stays private.',
    ],
    scope: 'Kolmi is for one class. Each class runs its own copy, with its own data. An admin is a student who looks after the class; there is no teacher account.',
  },

  how: {
    title: 'How it works',
    body: 'A team of agents runs once a day, on the schedule an admin sets.\n\nThe [[@shield gatekeeper]] reads each new note, strips names and private data, discards what adds nothing and decides which page it belongs to. The reason for each decision is kept in the AI log.\n\nThe [[@notebook notes agent]] writes what the gatekeeper lets through, and the [[@layout web agent]] lays it out as a page.',
    lead: 'Watch one pass take the two notes from above. It is a made-up session, shortened.',
    intro: 'At night the pass wakes up and takes what is new.',
    events: [
      {
        kind: 'prompt',
        text: 'Nightly pass · 2 new notes',
        note: 'Nobody presses anything: a schedule wakes the pass.',
      },
      {
        kind: 'step',
        icon: 'gatekeeper',
        running: 'Gatekeeper reading 2 new notes',
        done: 'Gatekeeper read 2 notes',
        output:
          'Same topic: CI/CD.\nNo names or private data.\nNothing to discard.\nGoes to: Deployment › CI/CD with GitHub Actions and Docker',
        duration: 1800,
        note: 'The gatekeeper goes first: the raw notes never reach the other two.',
      },
      {
        kind: 'step',
        icon: 'notes',
        running: 'Notes agent writing the topic',
        done: 'Notes agent wrote the topic',
        duration: 1600,
        note: 'Two notes become one explanation, in the house style.',
      },
      {
        kind: 'step',
        icon: 'web',
        running: 'Web agent laying out the page',
        done: 'Web agent updated the page',
        diff: {
          file: 'ci-cd.md',
          before: '# CI/CD with GitHub Actions and Docker\n',
          after:
            '# CI/CD with GitHub Actions and Docker\n\nEvery push triggers GitHub Actions…\n\n<Diagram: push → tests → build → registry → server>\n\n**The whole path runs by itself after each push.**\n',
        },
        duration: 1800,
        note: 'The page gets a diagram, because the idea has parts.',
      },
      {
        kind: 'answer',
        text: 'Done: 1 page updated from 2 notes. The raw notes stay on the server.',
        note: 'Only the summary goes out.',
      },
    ],
    table: {
      label: 'A raw note and a shared page compared',
      head: ['', 'Raw note', 'Shared page'],
      rows: [
        ['Who sees it', 'its author and the admins, until the pass takes it', 'the whole class'],
        ['What it looks like', 'free text and files', 'organized, with diagrams, tables, charts and interactive pieces'],
        ['Names and private data', 'whatever you wrote', 'stripped'],
      ],
    },
  },

  ask: {
    title: 'Ask the notes',
    body: 'The chat answers from the class’s own pages, not from what a model remembers.\n\nIt finds the passages closest to your question, answers with them and says which pages it used.\n\nAsk for a table or the steps of a procedure and it draws one.',
    label: 'A made-up conversation: a question answered from the notes, with its sources, and a note the chat proposes to make, waiting for a confirmation',
    question: 'What do the notes say about bean scopes?',
    answer: 'A scope decides when Spring creates a bean and how long it is reused. Most beans are `singleton`, one for the whole app. Use `request` when the bean holds state for a single request.',
    sources: 'Sources: Bean scopes',
    request: 'Make a note that the exam covers up to unit 4.',
    reply: 'Here is the note. Nothing is saved until you confirm it.',
    proposal: {
      label: 'Create a note',
      done: 'Created a note',
      args: { Title: 'Exam', Text: 'The exam covers up to unit 4.' },
      result: 'Note sent. Tonight the hive reads it.',
    },
    caption: 'A made-up conversation. The card works, with nothing behind it.',
    acts: 'The chat can act, but never on its own. Anything that changes something comes back as a card showing what would change, and it happens when you confirm. A student can leave and edit their own notes this way. An admin can also move pages, edit the timetable and look after the class’s people. It can report a problem with the app too. An admin turns the chat on and sets a daily limit per student.',
  },

  noteAi: {
    title: 'The AI in a note',
    body: 'The AI in a note helps you write your notes in class, where the topic is usually new.\n\nPress [[Ctrl]] + [[Enter]] on a line, or select some text and click [[@sparkles]].\n\nA question becomes notes on it, in its place. A line of your own stays, and the piece that shows it goes under it.',
    label: 'A note where “how git works” plus Ctrl + Enter becomes a heading, a sentence and a diagram of the four places your code goes',
  },

  courses: {
    title: 'From your notes to a course',
    body: 'Pick your notes and Kolmi turns them into a course: every topic with its theory and its practice.\n\nThe theory builds step by step, and the exercises are made to fit the topic.',
    label: 'Five Spring Boot notes become a route of topics; one topic’s theory opens, then the exercises of two others, each made to fit its topic',
  },

  ai: {
    title: 'Your own AI, connected',
    body: 'Kolmi has an MCP server: ask your AI about the class’s notes.',
    visual: 'Kolmi connects over MCP to Claude, Gemini, Cursor, GitHub Copilot and many more',
    more: 'and many more',
    terminal: {
      title: '~/biology — your AI',
      status: 'kolmi connected',
      question: 'what’s on Friday’s exam?',
      tool: 'kolmi (MCP) · searching your syllabus',
      answer: ['Unit 3 is in: photosynthesis and chlorophyll.', 'Question 3 is a sure thing: the teacher said so.'],
    },
  },

  today: {
    title: 'Around the notes',
    items: [
      { title: 'Live notes', text: 'Share what you write in class, and the rest follow it live.' },
      { title: 'Downloads', text: 'Any section as Markdown, for other uses such as NotebookLM.' },
      { title: 'The AI log', text: 'What each pass read and what it changed.' },
    ],
  },

  run: {
    title: 'Bring it to your class',
    body: 'You need Python, Node, a Supabase project and an API key for a model.\n\nEach class runs its own instance; the steps are in the README.',
    scope: 'Each class runs its own instance, with its own Supabase project and server. Nothing is shared between classes, and the keys stay in your `.env`.',
    cta: 'How to run it',
    short: 'You need Python, Node, a Supabase project and an API key. Each class runs its own instance.',
  },

  docs: {
    title: 'Documentation',
    items: [
      { title: 'The idea', text: 'The problem, the team of agents and why raw notes stay private.', href: `${blob}/docs/idea.md` },
      { title: 'Authentication and users', text: 'Accounts, roles and the class code.', href: `${blob}/docs/authentication.md` },
      { title: 'Features and actions', text: 'What the app does and how each action is built.', href: `${blob}/docs/features.md` },
      { title: 'The chat', text: 'What the model writes, how a question travels and how a change is proposed.', href: `${blob}/docs/chat.md` },
      { title: 'The MCP', text: 'Connecting your own AI: tokens, resources, prompt and evals.', href: `${blob}/docs/mcp.md` },
      { title: 'Actions as tools', text: 'How every feature is one action that the web, the chat and the MCP share.', href: `${blob}/docs/tools.md` },
      { title: 'Live notes', text: 'Following a class through someone’s notes.', href: `${blob}/docs/live-notes.md` },
      { title: 'Page format', text: 'How a page goes from the pass to the screen.', href: `${blob}/docs/page-format.md` },
      { title: 'Testing with real cases', text: 'The plan for trying it before the class does.', href: `${blob}/docs/testing.md` },
      { title: 'Data and privacy', text: 'What is stored, who sees it and what leaves the instance.', href: `${blob}/docs/privacy.md` },
      { title: 'Brand tone', text: 'How Kolmi sounds.', href: `${blob}/docs/brand-tone.md` },
      { title: 'Brand visuals', text: 'How to make an image that looks like Kolmi.', href: `${blob}/docs/brand-visuals.md` },
    ],
  },

  ecosystem: {
    title: 'Ecosystem',
    items: [
      {
        scene: 'curio',
        title: 'Curio',
        text: 'The reading companion that explains words and phrases in place, in context.',
        href: 'https://github.com/JoseEstevez520/curio',
        before: 'Kolmi has ',
        after: ' built in.',
        kind: 'noun',
        link: 'See it on GitHub',
        hint: 'Click the word',
      },
      {
        scene: 'elastic',
        title: 'elastic-ui',
        text: 'A Vue component library whose parts transform in place: a button becomes its dialog.',
        href: 'https://github.com/JoseEstevez520/elastic-ui',
      },
      {
        scene: 'skillnet',
        title: 'SkillNet',
        text: 'Where it all started.\n\nIt turns what you want to teach into courses, tutors and materials.\n\nKolmi’s philosophy and several of its ideas come from it, like turning your notes into a course.',
        href: 'https://github.com/ANFAIA/SkillNet',
      },
    ],
  },

  footer: {
    contact: 'Questions, or want it in your class? Write to me.',
    cta: 'Bring the hive to your class.',
    primary: 'Get the code',
    license: 'Open source under the MIT license.',
    security: 'Security issues follow SECURITY.md, never a public issue.',
  },

  links: {
    repo,
    linkedin: 'https://www.linkedin.com/in/jose-est%C3%A9vez-b9b761388',
    github: 'https://github.com/JoseEstevez520',
    x: 'https://x.com/JoseEstevez520',
    run: `${blob}/README.md#run-it-locally`,
    license: `${blob}/LICENSE`,
    security: `${blob}/SECURITY.md`,
  },
}
