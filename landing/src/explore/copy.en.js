const memex = 'https://ics.uci.edu/~ics1c/doc/VBush/section7.html'

export default {
  title: 'More about Explore',
  contest: 'https://www.burnthechat.com/',
  question: 'What could exploring with AI feel like outside a chat window?',
  lead: 'Explore is a mode in Kolmi. Type a topic and it builds a page you can wander through. Read a little, follow an idea, or change the piece in front of you. The map keeps track of where you went.',
  demo: {
    title: 'Follow a trail through hypertext',
    intro: 'Start with Hypertext. Click a word for an explanation. Right-click a paragraph for gestures, or tap it on a touchscreen. Try What if… on the paragraph about link direction, then follow an idea and open the map.',
    caption: 'Prepared pages and responses.',
  },
  references: [
    {
      year: '1945',
      title: 'Vannevar Bush, As We May Think (1945)',
      text: 'Bush’s memex would let a reader save and retrace a path through their documents.',
      href: memex,
    },
    {
      year: '1965',
      title: 'Ted Nelson, A File Structure for the Complex, the Changing, and the Indeterminate (1965)',
      text: 'Nelson used “hypertext” for material whose links give readers a choice of routes.',
      href: 'https://link.springer.com/chapter/10.1007/978-3-319-16925-5_9',
    },
    {
      year: '1968',
      title: 'Douglas Engelbart, The Mother of All Demos (1968)',
      text: 'The NLS demo showed people working with linked documents and editing together.',
      href: 'https://dougengelbart.org/mousesite/1968Demo.html',
    },
    {
      year: '2006',
      title: 'Gary Marchionini, Exploratory Search (2006)',
      text: 'When you search to learn, what you encounter changes what you look for next.',
      href: 'https://ils.unc.edu/courses/2018_fall/inls509_001/Reading/Marchionini06.pdf',
    },
    {
      year: '2023',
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
