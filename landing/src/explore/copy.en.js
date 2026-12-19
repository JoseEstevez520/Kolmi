const memex = 'https://ics.uci.edu/~ics1c/doc/VBush/section7.html'

export default {
  title: 'More about Explore',
  contest: 'https://www.burnthechat.com/',
  question: 'What could exploring with AI feel like outside a chat window?',
  lead: 'Explore is a mode in Kolmi. Type a topic and it builds a page you can wander through. Read a little, follow an idea, or change the piece in front of you. The map keeps track of where you went.',
  simulation: {
    title: 'Try the simulation',
    intro: 'Start with hypertext. Right-click the highlighted piece or tap its three dots. To open another page, follow the linked idea below.',
    caption: 'This example uses prepared pages and responses.',
    pages: {
      hypertext: {
        title: 'Hypertext',
        heading: 'Reading by association',
        before: 'A link lets you choose where to read next. Vannevar Bush imagined something related in 1945. In his ',
        term: 'memex',
        definition: 'An imagined desk that would let its owner store documents and link them into trails.',
        after: ', a reader could save a trail through their own collection of documents.',
        related: 'web',
        source: { title: 'As We May Think', href: memex },
      },
      trails: {
        title: 'Associative trails',
        heading: 'Saving the path',
        before: 'In Bush’s design, a reader could connect records on ',
        term: 'microfilm',
        definition: 'Film that stores much smaller photographs of pages so many records fit in a small space.',
        after: '. The links formed a trail that could be retraced or passed to someone else.',
        source: { title: 'As We May Think', href: memex },
      },
      web: {
        title: 'The World Wide Web',
        heading: 'Links between computers',
        before: 'Tim Berners-Lee proposed a web of linked notes at CERN. On the Web, a ',
        term: 'URL',
        definition: 'An address that tells a browser where to find a resource.',
        after: ' can point to a document on another computer.',
        source: { title: 'Information Management: A Proposal', href: 'https://www.w3.org/History/1989/proposal.html' },
      },
    },
    whatIf: {
      label: 'Direction of links',
      options: {
        'One way': 'A link takes you from one page to another. The destination can exist without recording which pages point to it.',
        'Both ways': 'Imagine if each link also appeared on its destination. From a page about hypertext, you could see which articles led readers there.',
      },
    },
  },
  gestures: [
    { label: 'Deeper', note: 'Open a page that goes further into the piece you picked.' },
    { label: 'Beside', note: 'Follow a related idea.' },
    { label: 'Compare with…', note: 'Compare the current material with a page you’ve already visited.' },
    { label: 'What if…', note: 'Change one variable and regenerate the selected piece. On a block, this can appear as a selector with preset values.' },
    { label: 'Rewrite', note: 'Ask for a different version of the piece.' },
    { label: 'I know this', note: 'Dim material you already know.' },
  ],
  references: [
    {
      title: 'Vannevar Bush, As We May Think (1945)',
      text: 'Bush’s memex would let a reader save and retrace a path through their documents.',
      href: memex,
    },
    {
      title: 'Ted Nelson, A File Structure for the Complex, the Changing, and the Indeterminate (1965)',
      text: 'Nelson used “hypertext” for material whose links give readers a choice of routes.',
      href: 'https://link.springer.com/chapter/10.1007/978-3-319-16925-5_9',
    },
    {
      title: 'Douglas Engelbart, The Mother of All Demos (1968)',
      text: 'The NLS demo showed people working with linked documents and editing together.',
      href: 'https://dougengelbart.org/mousesite/1968Demo.html',
    },
    {
      title: 'Gary Marchionini, Exploratory Search (2006)',
      text: 'When you search to learn, what you encounter changes what you look for next.',
      href: 'https://ils.unc.edu/courses/2018_fall/inls509_001/Reading/Marchionini06.pdf',
    },
    {
      title: 'Sensecape and Graphologue (UIST 2023)',
      text: 'Sensecape lets readers move between levels of detail. Graphologue turns a model’s answer into a diagram you can ask questions about.',
      href: 'https://arxiv.org/abs/2305.11483',
      extra: { title: 'Graphologue paper', href: 'https://arxiv.org/abs/2305.11473' },
    },
    {
      title: 'Maggie Appleton, Language Model Sketchbook',
      text: 'A set of prototypes that ask what a language model can do inside the interface you’re already using.',
      href: 'https://maggieappleton.com/lm-sketchbook/',
    },
  ],
}
