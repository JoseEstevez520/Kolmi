// The landing's texts in Spanish, key for key as en.js, following README.es.md.

const repo = 'https://github.com/JoseEstevez520/Kolmi'
const blob = `${repo}/blob/main`

export default {
  meta: {
    title: 'Kolmi · Aprende en colmena',
    imageAlt: 'El logo de Kolmi junto al nombre, sobre el degradado de miel, con el lema Learn as a hive.',
    description:
      'Kolmi es donde una clase junta sus apuntes: cada uno deja los suyos y, cada noche, una IA los convierte en páginas compartidas que la clase puede leer y a las que puede preguntar.',
  },

  nav: {
    label: 'Secciones',
    how: 'Cómo funciona',
    chat: 'Chat',
    ai: 'Tu IA',
    code: 'Código',
    switchLocale: 'Read in English',
  },

  hive: {
    join: 'Por la noche, Kolmi las convierte en un apunte',
    label: 'Notas sueltas de dos estudiantes, y la página de la clase escrita a partir de todas',
    notes: [
      { by: 'Ana', text: 'github actions pasa los tests en cada push' },
      { by: 'Leo', text: 'si pasan → imagen de docker al registry' },
      { by: 'Ana', text: 'el servidor la baja de ahí' },
      { by: 'Leo', text: 'si fallan no se despliega nada. rollback = imagen anterior' },
    ],
    artifact: {
      tag: 'Artefacto',
      title: 'Prueba el pipeline',
      toggle: ['Los tests pasan', 'Los tests fallan'],
      steps: ['push', 'tests', 'build', 'registry', 'despliegue'],
      ok: 'Desplegado: el servidor usa la imagen nueva.',
      stop: 'Parado en los tests: no se despliega nada.',
    },
    page: {
      title: 'CI/CD con GitHub Actions y Docker',
      line: 'Cada push pasa los tests, construye una imagen de Docker y la sube a un registry, de donde la baja el servidor.',
      steps: ['git push', 'GitHub Actions', 'registry', 'servidor'],
      points: ['Si fallan los tests, no se despliega nada.', 'Rollback: se despliega la imagen anterior.'],
      foot: 'De 4 notas de Ana y Leo · anoche',
    },
  },

  hero: {
    slogan: 'Aprende en colmena.',
    lead: 'Los apuntes de la clase en un sitio, y una IA que los escribe contigo.',
    scope: 'Para una clase, en su propio servidor.',
    primary: 'Llévalo a tu clase',
  },

  demo: {
    label: 'Dos notas sueltas sobre CI/CD y la página compartida que Kolmi escribió con ellas',
    notes: [
      'ci/cd: cada vez que hago push github actions pasa los tests solo. si pasan construye la imagen de docker. todo va en un yaml dentro de .github/workflows',
      'despues del build la imagen se sube a un registry y el servidor la baja de ahi. si fallan los tests no se despliega nada. para hacer rollback se despliega la imagen anterior',
    ],
    noteDate: 'Anoche',
    noteStatus: 'En los apuntes',
    page: {
      title: 'CI/CD con GitHub Actions y Docker',
      intro:
        'CI/CD automatiza lo que hacías a mano tras cada cambio. Cada push dispara **GitHub Actions**: pasa los tests, construye una **imagen de Docker** y la sube a un **registry**, de donde la descarga el servidor.',
      diagramLabel:
        'Un git push dispara GitHub Actions, que pasa los tests, construye la imagen de Docker y la sube a un registry; el servidor descarga la imagen de ahí',
      push: 'git push',
      triggers: 'dispara',
      actions: 'GitHub Actions',
      actionsNote: 'ejecuta las tareas automáticas',
      tests: 'tests',
      build: 'docker build',
      pushImage: 'docker push',
      registry: 'registry',
      pulls: 'descarga',
      server: 'el servidor baja la imagen',
      conclusion: 'Todo el camino se hace solo tras cada push.',
    },
    caption: 'Dos notas sueltas entran, una página sale. Es una pasada nocturna real.',
  },

  what: {
    title: '¿Qué es Kolmi?',
    body: [
      'Todas las clases acaban igual. Los apuntes están en chats, en carpetas en la nube y en fotos de la pizarra.\n\nDos personas apuntaron lo mismo de forma distinta, nadie sabe qué versión es la buena, y lo que necesitas antes del examen está en el cuaderno de otro.',
      'En Kolmi cada uno deja lo que tiene, con sus palabras y sin formato. Cada noche la colmena lee lo nuevo y juzga cada nota: la junta con lo que la clase ya tiene, quita nombres y datos privados y descarta lo que no aporta. Lo que queda se convierte en las páginas de la clase, organizadas como una guía de estudio, con un diagrama donde una idea tiene partes y una tabla o gráfica donde importan los números. La nota en bruto sigue siendo privada.',
    ],
    scope: 'Kolmi es para una clase. Cada clase lleva su propia copia, con sus propios datos. Un admin es un estudiante que cuida de la clase; no hay cuenta de profesor.',
  },

  how: {
    title: 'Cómo funciona',
    body: 'Un equipo de agentes trabaja una vez al día, con el horario que fija un admin.\n\nEl [[@shield portero]] lee cada nota nueva, quita nombres y datos privados, descarta lo que no aporta y decide a qué página va. El motivo de cada decisión queda en el registro de la IA.\n\nEl [[@notebook agente de notas]] escribe lo que el portero deja pasar, y el [[@layout agente web]] la maqueta como página.',
    lead: 'Mira una pasada con las dos notas de arriba. Es una sesión inventada y resumida.',
    intro: 'De noche la pasada se despierta y recoge lo nuevo.',
    events: [
      {
        kind: 'prompt',
        text: 'Pasada nocturna · 2 notas nuevas',
        note: 'Nadie pulsa nada: la pasada la despierta un horario.',
      },
      {
        kind: 'step',
        icon: 'gatekeeper',
        running: 'El portero lee 2 notas nuevas',
        done: 'El portero leyó 2 notas',
        output:
          'Mismo tema: CI/CD.\nSin nombres ni datos privados.\nNada que descartar.\nVa a: Despliegue › CI/CD con GitHub Actions y Docker',
        duration: 1800,
        note: 'El portero va primero: las notas en bruto nunca llegan a los otros dos.',
      },
      {
        kind: 'step',
        icon: 'notes',
        running: 'El agente de notas escribe el tema',
        done: 'El agente de notas escribió el tema',
        duration: 1600,
        note: 'Dos notas se vuelven una explicación, con el estilo de la casa.',
      },
      {
        kind: 'step',
        icon: 'web',
        running: 'El agente web maqueta la página',
        done: 'El agente web actualizó la página',
        diff: {
          file: 'ci-cd.md',
          before: '# CI/CD con GitHub Actions y Docker\n',
          after:
            '# CI/CD con GitHub Actions y Docker\n\nCada push dispara GitHub Actions…\n\n<Diagrama: push → tests → build → registry → servidor>\n\n**Todo el camino se hace solo tras cada push.**\n',
        },
        duration: 1800,
        note: 'La página lleva un diagrama, porque la idea tiene partes.',
      },
      {
        kind: 'answer',
        text: 'Hecho: 1 página actualizada con 2 notas. Las notas en bruto se quedan en el servidor.',
        note: 'Solo sale el resumen.',
      },
    ],
    table: {
      label: 'Una nota en bruto y una página compartida, comparadas',
      head: ['', 'Nota en bruto', 'Página compartida'],
      rows: [
        ['Quién la ve', 'su autor y los admins, hasta que la pasada la recoge', 'toda la clase'],
        ['Cómo es', 'texto libre y archivos', 'organizada, con diagramas, tablas, gráficas y piezas interactivas'],
        ['Nombres y datos privados', 'lo que hayas escrito', 'eliminados'],
      ],
    },
  },

  ask: {
    title: 'Pregunta a los apuntes',
    body: 'El chat responde con las páginas de la clase, no con lo que un modelo recuerda.\n\nBusca los pasajes más cercanos a tu pregunta, responde con ellos y dice qué páginas usó.\n\nSi pides una tabla o los pasos de un procedimiento, la dibuja.',
    label: 'Una conversación inventada: una pregunta respondida con los apuntes, con sus fuentes, y una nota que el chat propone crear, a la espera de confirmación',
    question: '¿Qué dicen los apuntes sobre los scopes de un bean?',
    answer: 'Un scope decide cuándo crea Spring un bean y cuánto tiempo se reutiliza. Casi todos son `singleton`, uno para toda la aplicación. Usa `request` cuando el bean guarda estado de una sola petición.',
    sources: 'Fuentes: Scopes de un bean',
    request: 'Apunta que el examen llega hasta la unidad 4.',
    reply: 'Aquí tienes la nota. No se guarda nada hasta que la confirmes.',
    proposal: {
      label: 'Crear una nota',
      done: 'Nota creada',
      args: { Título: 'Examen', Texto: 'El examen llega hasta la unidad 4.' },
      result: 'Nota enviada. Esta noche la colmena la lee.',
    },
    caption: 'Una conversación inventada. La tarjeta funciona, sin nada detrás.',
    acts: 'El chat puede actuar, pero nunca por su cuenta. Todo lo que cambia algo vuelve como una tarjeta que enseña qué cambiaría, y ocurre cuando lo confirmas. Un estudiante puede dejar y editar sus notas así. Un admin además puede mover páginas, editar el horario y cuidar de la gente de la clase. También puede avisar de un problema de la app. Un admin enciende el chat y fija un límite diario por estudiante.',
  },

  noteAi: {
    title: 'La IA en una nota',
    body: 'La IA en una nota te ayuda a escribir tus apuntes en clase, cuando el tema suele ser nuevo.\n\nPulsa [[Ctrl]] + [[Intro]] en una línea, o selecciona un texto y pulsa [[@sparkles]].\n\nUna pregunta se convierte en apuntes sobre ella, en su sitio. Una línea tuya se queda, y debajo aparece la pieza que la muestra.',
    label: 'Una nota donde «how git works» más Ctrl + Intro se convierte en un título, una frase y un diagrama de los cuatro sitios por los que pasa tu código',
  },

  courses: {
    title: 'De tus apuntes a un curso',
    body: 'Elige tus apuntes y Kolmi los convierte en un curso: cada tema con su teoría y su práctica.\n\nLa teoría se construye paso a paso, y los ejercicios están hechos a medida del tema.',
    label: 'Cinco apuntes de Spring Boot se convierten en una ruta de temas; se abre la teoría de uno y los ejercicios de otros dos, cada uno hecho a medida',
  },

  ai: {
    title: 'Tu propia IA, conectada',
    body: 'Kolmi tiene un servidor MCP: pregúntale a tu IA por los apuntes de la clase.',
    visual: 'Kolmi se conecta por MCP con Claude, Gemini, Cursor, GitHub Copilot y muchas más',
    more: 'y muchas más',
    terminal: {
      title: '~/biologia — tu IA',
      status: 'kolmi conectado',
      question: '¿qué entra en el examen del viernes?',
      tool: 'kolmi (MCP) · buscando en tu temario',
      answer: ['Entra el tema 3: fotosíntesis y clorofila.', 'La pregunta 3 cae seguro: lo dijo el profe.'],
    },
  },

  today: {
    title: 'Alrededor de los apuntes',
    items: [
      { title: 'Apuntes en directo', text: 'Comparte lo que escribes en clase y el resto lo sigue al momento.' },
      { title: 'Descargas', text: 'Cualquier sección en Markdown, para otros usos como NotebookLM.' },
      { title: 'El registro de la IA', text: 'Qué leyó cada pasada y qué cambió.' },
    ],
  },

  run: {
    title: 'Llévalo a tu clase',
    body: 'Necesitas Python, Node, un proyecto de Supabase y una clave de API de un modelo.\n\nCada clase lleva su propia instancia; los pasos están en el README.',
    scope: 'Cada clase lleva su propia instancia, con su propio proyecto de Supabase y su propio servidor. No se comparte nada entre clases, y las claves se quedan en tu `.env`.',
    cta: 'Cómo montarlo',
    short: 'Necesitas Python, Node, un proyecto de Supabase y una clave de API. Cada clase lleva su propia instancia.',
  },

  docs: {
    title: 'Documentación',
    items: [
      { title: 'La idea', text: 'El problema, el equipo de agentes y por qué las notas en bruto son privadas.', href: `${blob}/docs/idea.md` },
      { title: 'Autenticación y usuarios', text: 'Cuentas, roles y el código de clase.', href: `${blob}/docs/authentication.md` },
      { title: 'Funciones y acciones', text: 'Qué hace la app y cómo se construye cada acción.', href: `${blob}/docs/features.md` },
      { title: 'El chat', text: 'Qué escribe el modelo, cómo viaja una pregunta y cómo se propone un cambio.', href: `${blob}/docs/chat.md` },
      { title: 'El MCP', text: 'Conectar tu propia IA: tokens, recursos, prompt y evals.', href: `${blob}/docs/mcp.md` },
      { title: 'Acciones como herramientas', text: 'Cómo cada función es una acción que comparten la web, el chat y el MCP.', href: `${blob}/docs/tools.md` },
      { title: 'Apuntes en directo', text: 'Seguir una clase a través de los apuntes de alguien.', href: `${blob}/docs/live-notes.md` },
      { title: 'Formato de página', text: 'Cómo llega una página de la pasada a la pantalla.', href: `${blob}/docs/page-format.md` },
      { title: 'Pruebas con casos reales', text: 'El plan para probarlo antes de que lo use la clase.', href: `${blob}/docs/testing.md` },
      { title: 'Datos y privacidad', text: 'Qué se guarda, quién lo ve y qué sale de la instancia.', href: `${blob}/docs/privacy.md` },
      { title: 'Tono de marca', text: 'Cómo suena Kolmi.', href: `${blob}/docs/brand-tone.md` },
      { title: 'Imágenes de marca', text: 'Cómo hacer una imagen que parezca de Kolmi.', href: `${blob}/docs/brand-visuals.md` },
    ],
  },

  ecosystem: {
    title: 'Ecosistema',
    items: [
      {
        scene: 'curio',
        title: 'Curio',
        text: 'El lector que te explica palabras y frases ahí mismo, en su contexto.',
        href: 'https://github.com/JoseEstevez520/curio',
        before: 'Kolmi lleva dentro a ',
        after: '.',
        kind: 'nombre',
        link: 'Ver en GitHub',
        hint: 'Pulsa la palabra',
      },
      {
        scene: 'elastic',
        title: 'elastic-ui',
        text: 'Una librería de componentes para Vue en la que cada pieza se transforma: un botón se vuelve su diálogo.',
        href: 'https://github.com/JoseEstevez520/elastic-ui',
      },
      {
        scene: 'skillnet',
        title: 'SkillNet',
        text: 'Donde empezó todo.\n\nConvierte lo que quieres enseñar en cursos, tutores y materiales.\n\nDe ahí vienen la filosofía de Kolmi y varias de sus ideas, como sacar un curso de tus apuntes.',
        href: 'https://github.com/ANFAIA/SkillNet',
      },
    ],
  },

  footer: {
    contact: '¿Dudas, o lo quieres en tu clase? Escríbeme.',
    cta: 'Lleva la colmena a tu clase.',
    primary: 'Ver el código',
    license: 'Código abierto con licencia MIT.',
    security: 'Los problemas de seguridad van por SECURITY.md, nunca en un issue público.',
  },

  links: {
    repo,
    linkedin: 'https://www.linkedin.com/in/jose-est%C3%A9vez-b9b761388',
    github: 'https://github.com/JoseEstevez520',
    x: 'https://x.com/JoseEstevez520',
    run: `${blob}/README.es.md#en-local`,
    license: `${blob}/LICENSE`,
    security: `${blob}/SECURITY.md`,
  },
}
