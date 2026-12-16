---
tipo: investigacion
fecha: 2026-12-15
tags: [kolmi, explorar, espacios, lienzo, zoom, genui]
---

# Espacios e interfaces espaciales para explorar

Consultado el 2026-12-15. Las fuentes son búsquedas web de esta ronda; los enlaces son los que aparecieron en ellas. Lo no encontrado va en "Sin verificar".

## Hechos clave
- Pad++ (Bederson y Hollan, UIST 1994) define la interfaz de zoom. En 1996 (JVLC) se introduce el término "semantic zoom": al alejar se muestra una versión simplificada del objeto [1][2].
- Make Real de tldraw (2023) convierte un boceto en una web funcional; tldraw computer es un producto distinto, creado con el equipo de Google AI, de flujos en nodos [3][4].
- Infinite Craft (Neal Agarwal, 31 de enero de 2024) combina elementos y genera el resultado con LLaMA 2 alojado en Together AI. Cada combinación se guarda, así que el resultado es el mismo para todos [5].
- Co-STORM (Stanford, EMNLP 2024) hace que varios agentes conversen mientras el usuario mira un mapa jerárquico que se actualiza. El código es MIT [6][7].
- Ink & Switch publicó en junio de 2025 el ensayo "Malleable software", sobre herramientas que el propio usuario adapta [8].
- Google lanzó "dynamic view" en Gemini el 18 de noviembre de 2025: genera una interfaz HTML/CSS/JS por consulta con Gemini 3 Pro, con herramientas de búsqueda e imagen [9].
- Claude: "Imagine with Claude" se presentó como vista previa de investigación en septiembre de 2025 y Anthropic lo ha llevado a los gráficos en chat en beta [10][11].
- No he encontrado el "Monogram" que mencionas como referencia de morphing. Tampoco una demo de Gemini que genere un sistema operativo en directo: sí hay un prototipo de Google de junio de 2025 (sistema operativo neuronal con Gemini 2.5 Flash-Lite) [12].

## Tabla de referencias

| Referencia | Forma del espacio | Qué hace el clic | Qué la hace funcionar o fallar | Estado / fecha | Enlace |
|---|---|---|---|---|---|
| Pad++ | Zoom infinito sobre un plano | Zoom a un objeto; al alejar se simplifica | Semantic zoom para no saturar al alejar | Investigación, 1994-1996 | [1][2] |
| Make Real (tldraw) | Lienzo con boceto | Pulsar para generar la web del boceto | Depende de un modelo de visión; viral en 2023 | Producto de tldraw; estado actual no verificado | [3] |
| tldraw computer | Lienzo de nodos de IA | Conectar componentes de generación | Fuente secundaria; sin precio ni estado verificados | Presentado en AI Engineer 2025 | [4] |
| Infinite Craft | Mesa de objetos | Arrastrar un elemento sobre otro | Resultados guardados y compartidos; contenido filtrado | Lanzado 31-01-2024; modelo actual no verificado | [5] |
| Co-STORM | Mapa jerárquico que crece | Observar o intervenir en la conversación de agentes | El mapa organiza lo reunido mientras los agentes hablan | EMNLP 2024; código MIT | [6][7] |
| Obsidian Canvas | Lienzo infinito | Arrastrar notas, webs y adjuntos | Formato JSON Canvas; sin IA en el núcleo | Función nativa, precio gratis | [13] |
| Luminate | Rejilla de dimensiones | Elegir dimensiones y ordenar respuestas | Las dimensiones vienen de un primer paso del modelo | CHI 2024 | [14] |
| Google dynamic view | UI generada por consulta | Interactuar con la UI generada | Latencia alta ("a minute or more") y errores ocasionales | Experimento en Gemini; 18-11-2025 | [9] |
| Imagine with Claude | UI generada al hacer clic | Pulsar un botón o menú genera la función | Sin datos persistentes entre sesiones (según una fuente) | Vista previa sep. 2025; beta en chat 2026 | [10][11] |
| Ink & Switch, Malleable software | Herramientas adaptables | Adaptar la herramienta al propio uso | Ensayo, no producto | Junio 2025 | [8] |
| Explorable explanations | Explicación con controles | Mover un control y ver el efecto | Guía la atención hacia un fenómeno; no es generada | Ensayo de Bret Victor, 10-03-2011; postdata de feb. 2024 | [15][16] |
| Matuschak, notas apiladas | Columnas horizontales de notas enlazadas | Abrir una nota al lado de otra | Pensado para ver varias notas a la vez | Notas públicas; diseño descrito por terceros | [17] |
| Obsidian, WebSim | Web infinita generada | Seguir un enlace que se genera | Depende del modelo y de la caché | WebSim: fuentes secundarias | [18] |

## Tabla por las cinco formas de Kolmi

| Forma de Explorar | Referencias más cercanas |
|---|---|
| 1. Sustitución en el sitio | Make Real (lienzo que cambia), Google dynamic view (una UI por consulta), Imagine with Claude |
| 2. Lienzo que se desplaza | Obsidian Canvas, Co-STORM (mapa que crece), Infinite Craft (mesa) |
| 3. Zoom infinito | Pad++ (semantic zoom), WebSim (web infinita) |
| 4. Mesa de objetos | Infinite Craft (combinar), Luminate (dimensiones), Obsidian Canvas |
| 5. Ramas laterales | Matuschak (columnas de notas). Co-STORM es un árbol, no una columna lateral: encaja solo de forma parcial |

## Secciones

### Zoom y lienzos
- Pad++ es la referencia histórica del zoom semántico [1][2].
- Obsidian Canvas tiene espacio infinito y JSON Canvas como formato [13]. No genera contenido.
- Make Real y tldraw computer son de tldraw; los dos son productos distintos [3][4].

### Mesa de objetos y combinación
- Infinite Craft muestra cómo guardar el resultado de cada combinación y compartirlo [5].
- Luminate propone dimensiones generadas a partir de un prompt y coloca las respuestas en una o dos dimensiones [14].

### Interfaces generadas por consulta
- Google dynamic view (Gemini 3 Pro, con herramientas de imagen y búsqueda, según el blog) [9].
- Imagine with Claude: UI generada en tiempo real [10][11].
- Prototipo de Google de junio de 2025: sistema operativo neuronal con Gemini 2.5 Flash-Lite [12].

### Ramas y columnas
- Matuschak describe las notas enlazadas en horizontal [17]. El nombre "stacked notes" lo usa un tercero; no he encontrado su ensayo primario.

### Explicaciones explorables
- Ensayo de Bret Victor, 2011, y blog de Nicky Case [15][16]. Distill no tiene el ensayo; su única aparición en la búsqueda es un artículo de 2020 sobre artículos interactivos.

### Otros productos de lienzo IA (fuentes secundarias)
- Flora: lienzo de nodos con más de 50 modelos, según una comparativa [19].
- Heptabase, Kosmik y Muse (ahora Allume): tarjetas y tableros propios del usuario [19].

## Contradicciones
- Imagine with Claude: la fuente de 2025 dice que era de cinco días y solo para Claude Max; otra fuente dice que en marzo de 2026 llegó como beta a los gráficos del chat. Son dos momentos distintos y un solo producto; el alcance actual no está verificado [10][11].
- Muse y Allume: una fuente lo llama Muse; la misma comparativa dice que ahora se llama Allume. No he comprobado el cambio de nombre en la web de la empresa.
- Google dynamic view: el blog dice Gemini 3 Pro; la búsqueda de la primera ronda no lo confirmaba. Aquí lo tomo del blog [9].

## Sin verificar
- Monogram (morphing o transiciones): no encontrado.
- Prezi, Raskin (The Humane Interface) y Miller columns: no revisados en esta ronda.
- Roam sidebar: no revisado.
- Wordcraft (co-escritura): solo aparece como cita en un paper de 2026; sin fuente primaria.
- Precio actual de tldraw computer, Heptabase, Kosmik, Flora y Krea: no verificado.
- Financiación de Flora (42 M USD, enero de 2026): solo en una fuente secundaria.
- Que Infinite Craft siga usando LLaMA 2 hoy: el dato es de cobertura de 2024.
- Un "live demo" de Gemini que genere un sistema operativo: no encontrado.

## Fuentes
1. Pad++ UIST 1994: https://www.cs.umd.edu/projects/hcil/jazz/learn/papers/uist-94-pad.pdf (consultado 2026-12-15)
2. Pad++ JVLC 1996: https://mrl.cs.nyu.edu/publications/jvlc-96-pad/jvlc-96-pad.pdf (consultado 2026-12-15)
3. tldraw, casos de uso de canvas con IA: https://www.latent.space/p/tldraw (consultado 2026-12-15; fuente secundaria)
4. tldraw computer en AI Engineer 2025: https://www.ai.engineer/talks/1C2TdPkj6aQ-tldraw-computer (consultado 2026-12-15)
5. Infinite Craft, cobertura y descripción: https://en.wikipedia.org/wiki/Infinite_Craft (consultado 2026-12-15)
6. Co-STORM, arXiv: https://arxiv.org/abs/2408.15232 (consultado 2026-12-15)
7. Código de STORM y Co-STORM: https://github.com/stanford-oval/storm (consultado 2026-12-15)
8. Ink & Switch, "Malleable software": https://www.inkandswitch.com/essay/malleable-software/ (consultado 2026-12-15)
9. Google Research, "Generative UI: a rich, custom, visual interactive user experience for any prompt", 18-11-2025: https://research.google/blog/generative-ui-a-rich-custom-visual-interactive-user-experience-for-any-prompt/ (consultado 2026-12-15)
10. Claude, "Claude now creates interactive charts, diagrams and visualizations": https://claude.com/blog/claude-builds-visuals (consultado 2026-12-15)
11. Imagine with Claude, cobertura de prensa (Heise, Impress Watch, TestingCatalog): https://www.testingcatalog.com/anthropic-experiments-with-an-agent-for-gereating-ui-on-the-fly (consultado 2026-12-15; fuente secundaria)
12. Google Developers, "Simulating a neural operating system with Gemini 2.5 Flash-Lite": https://developers.googleblog.com/en/simulating-a-neural-operating-system-with-gemini-2-5-flash-lite/ (consultado 2026-12-15)
13. Obsidian, ayuda de Canvas: https://obsidian.md/help/plugins/canvas (consultado 2026-12-15)
14. Luminate, CHI 2024: https://arxiv.org/abs/2310.12953 y https://luminate-research.github.io (consultado 2026-12-15)
15. Bret Victor, "Explorable Explanations": https://worrydream.com/ExplorableExplanations/ (consultado 2026-12-15)
16. Nicky Case, "Explorable Explanations": https://blog.ncase.me/explorable-explanations (consultado 2026-12-15)
17. Andy Matuschak, notas de trabajo: https://notes.andymatuschak.org/ (consultado 2026-12-15)
18. WebSim, wiki de usuarios: https://latent.space/wiki/websim-ai-0309f8a4/ (consultado 2026-12-15; fuente secundaria)
19. Comparativas de canvas IA 2026 (Dev Community, Storyflow, Fabric, otros): https://dev.to/alexmercer_creatives/why-ai-workflow-canvas-tools-are-the-future-of-creative-work-and-which-one-actually-works-3g94 (consultado 2026-12-15; fuentes comerciales, tomar con cautela)
