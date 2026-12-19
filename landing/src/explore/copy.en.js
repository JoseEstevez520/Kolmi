const commons = 'https://commons.wikimedia.org/wiki/File:'
const shareAlike = 'https://creativecommons.org/licenses/by-sa/3.0/'

export default {
  title: 'More about Explore',
  contest: 'https://www.burnthechat.com/',
  demo: {
    title: 'Follow a trail through hypertext',
    intro: 'Click a word for an explanation. Right-click a paragraph for gestures, or tap it on a touchscreen. Try What if… on the paragraph about link direction, then follow an idea and open the map.',
    caption: 'Interactive demo with prepared pages and responses.',
  },
  references: [
    {
      year: '1945',
      title: 'Bush imagines the memex',
      text: 'A reader could join documents into a trail and retrace it later.',
      href: 'https://ics.uci.edu/~ics1c/doc/VBush/section7.html',
      photo: {
        name: 'bush', width: 682, height: 700, alt: 'Vannevar Bush at Berkeley in 1940',
        credit: 'US Department of Energy', license: 'Public domain',
        source: commons + 'Vannevar_Bush_1940.jpg',
      },
    },
    {
      year: '1965',
      title: 'Nelson describes hypertext',
      text: 'In Ted Nelson’s work on Xanadu, linked text gives readers a choice of routes.',
      href: 'https://link.springer.com/chapter/10.1007/978-3-319-16925-5_9',
      photo: {
        name: 'nelson', width: 467, height: 700, alt: 'Ted Nelson presenting Project Xanadu in 2011',
        credit: 'Dgies', license: 'CC BY-SA 3.0', licenseUrl: shareAlike,
        source: commons + 'Ted_Nelson_at_SuperHappyDevHouse.jpg',
      },
    },
    {
      year: '1968',
      title: 'Engelbart shows NLS',
      text: 'The live demo shows people working with linked documents and editing together.',
      href: 'https://dougengelbart.org/mousesite/1968Demo.html',
      photo: {
        name: 'engelbart', width: 510, height: 700, alt: 'Douglas Engelbart rehearsing the 1968 NLS demo',
        credit: 'SRI International', license: 'CC BY-SA 3.0', licenseUrl: shareAlike,
        source: commons + 'SRI_Douglas_Engelbart_1968.jpg',
      },
    },
    {
      year: '1990',
      title: 'The first web server',
      text: 'At CERN, Tim Berners-Lee uses this NeXT workstation to run the first web server.',
      href: 'https://home.cern/science/computing/birth-web',
      photo: {
        name: 'cern', width: 700, height: 525, alt: 'The NeXT workstation used as the first web server at CERN',
        credit: 'Coolcaesar at English Wikipedia', license: 'CC BY-SA 3.0', licenseUrl: shareAlike,
        source: commons + 'First_Web_Server.jpg',
      },
    },
  ],
}
