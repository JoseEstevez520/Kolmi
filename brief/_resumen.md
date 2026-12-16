---
tipo: investigacion
fecha: 2026-12-15
tags: [kolmi, explorar, resumen, investigacion]
---

# Modo Explorar para Kolmi: resumen

Consultas hechas el 2026-12-15. Detalle y fuentes en los otros tres ficheros de esta carpeta.

## Hechos clave
- Monid es una capa de herramientas para agentes con pago por uso desde un saldo: 4.500+ herramientas según su web (ver `monid.md`).
- El "hackathon" del que hablas es "We Just Killed" (Shengkun Ye, creador de MonidHQ): 4.000 USD en créditos de Claude y Monid. No encontré a Monid como sponsor formal.
- Ya existen mapas que se expanden desde un nodo: Connected Papers y ResearchRabbit (grafos de papers) y NotebookLM (mapa mental de sus fuentes).
- Co-STORM (Stanford, MIT) mantiene un mapa jerárquico que se actualiza mientras varios agentes conversan con el usuario.
- Google Dynamic view y Learn Your Way generan interactivos o guías a partir de un tema o libro, con un mapa mental como una de las salidas.
- Study Mode (ChatGPT), el modo Learning (Claude) y Khanmigo son tutores de chat socrático; ninguno que yo haya visto usa un mapa como menú.
- Elicit publica sus precios: Pro 49 USD/usuario/mes y Scale 229 USD/usuario/mes, facturado al año.
- Hay papers de 2025-2026 para prerrequisitos con LLM y embeddings (LECDPR, KnowLP) y de curiosidad como brecha en la red de temas (ACL 2025).
- Contradicciones de precio y de cifras de Monid: anotadas en cada fichero.

## Referentes más cercanos (8-10)

| # | Producto | Por qué está cerca | Enlace |
|---|---|---|---|
| 1 | Co-STORM (Stanford) | Mapa que crece mientras el usuario observa; código MIT | https://github.com/stanford-oval/storm |
| 2 | NotebookLM mind maps (Google) | Mapa a partir de fuentes; zoom, plegar y preguntar sobre un nodo | https://support.google.com/notebooklm/answer/16212283?hl=en |
| 3 | Connected Papers | Grafo de papers desde una semilla | https://www.connectedpapers.com/about |
| 4 | ResearchRabbit | Expandir desde un paper y ajustar la recomendación al seleccionar | https://www.researchrabbit.ai |
| 5 | Google Dynamic view (Gemini) | UI interactiva generada por consulta | https://research.google/blog/generative-ui-a-rich-custom-visual-interactive-user-experience-for-any-prompt/ |
| 6 | Learn Your Way (Google) | Libro convertido en quiz, audio y mapas mentales | https://research.google/blog/learn-your-way-reimagining-textbooks-with-generative-ai/ |
| 7 | InfraNodus | Grafo de conceptos con detección de huecos | https://infranodus.com/about/how-it-works |
| 8 | Oboe | Curso sobre un tema y temas relacionados para seguir | https://www.techradar.com/ai-platforms-assistants/gemini/oboe-just-launched-its-an-ai-powered-platform-that-helps-you-learn-anything |
| 9 | Albus / Flowith | Lienzo con IA para investigar | https://www.eesel.ai/blog/en/flowith-alternatives.md (secundaria) |
| 10 | Khanmigo / ChatGPT Study Mode | Aprendizaje guiado, sin mapa | https://khanmigo.ai/pricing y https://help.openai.com/en/articles/11780217-using-study-mode-in-chatgpt |

## Patrones que se repiten
- Semilla y expansión: un punto de partida y el grafo crece desde él (Connected Papers, ResearchRabbit, Oboe).
- Mapa como índice de un documento (NotebookLM, Learn Your Way): el mapa resume fuentes que el usuario ya tiene.
- Chat socrático de una pregunta cada vez (Study Mode, Claude, Khanmigo): el mapa no aparece.
- Lienzos y tarjetas de trabajo propio (Heptabase, Scrintal, Flowith): el usuario construye el mapa, no lo recibe.

## Lo que falta en los referentes revisados
- Un mapa de 4-6 nodos generado para un tema libre, donde cada nodo se despliega en el mismo sitio con UI generada.
- Citas de fuentes dentro de ese despliegue.
- Una exploración que no escribe en las notas del usuario: los que mezclan mapa y UI (NotebookLM, Co-STORM) están ligados a sus fuentes o a su cuenta.
- Lo que sí aparece en Gemini Dynamic view y Google Search (interactivos por consulta) no tiene mapa de nodos persistente.

## Ideas de ML que encajan (para decidir)
1. Grafo de prerrequisitos con embeddings y contraste para ordenar los nodos (LECDPR, KnowLP).
2. Detección de huecos en la red de temas para elegir qué nodos ofrecer (ACL 2025 sobre curiosidad; InfraNodus como referencia).
3. Siguiente nodo con un modelo ligero de lo que el alumno ya ha abierto (knowledge tracing en versión simple).

## Monid, en corto
Capa de herramientas para agentes: un saldo, endpoints de datos de pago por uso y un flujo de búsqueda, inspección y ejecución. Integra vía MCP, API, CLI o skill. Ver `monid.md`.

## Sin verificar (resumen)
- Precios oficiales de Perplexity (404), de Oboe (403) y de Monid por endpoint.
- Estado actual de Gemini Dynamic view.
- Plazo del hackathon "We Just Killed".
- Undermind, SciSpace, Consensus, Kimi, Miro AI, Whimsical, Mapify, tldraw computer, Synthesis, Brilliant, Illuminate: no revisados en profundidad.

## Contradicciones (resumen)
- Monid: 4.500+ herramientas (web oficial) frente a 200+ o 1.800+ (agregadores); financiación 2,1 M frente a 7,7 M USD.
- Perplexity Labs: 50 frente a 25 consultas al mes.
- Thesys: precio por tokens (docs) frente a por llamadas (agregador).
- Khanmigo: 4 USD/mes en EE. UU. según ayuda frente a página de precios sin país.

## Siguiente paso
Abrir `referentes_exploracion_visual.md` y `aprendizaje_y_ui_generativa.md` para ver fuentes y el detalle de cada caso antes de elegir el patrón de interacción.

## Fuentes
Las fuentes numeradas están al final de cada fichero: `referentes_exploracion_visual.md`, `aprendizaje_y_ui_generativa.md`, `monid.md` y `ml_academica_y_modelo_alumno.md`.

---

## Segunda ronda (2026-12-15)

Ficheros nuevos: `elicitive_ui_2609_23642.md`, `espacios_e_interfaces_espaciales.md` y `papers_hci_ml_2023_2026.md`.

### Hechos clave
- El paper 2609.23642 (Elicitive UIs, 20-09-2026) propone que la UI generada incluya técnicas para sacar preferencias, con un espacio de seis ejes. Su sonda Ditto usa Claude Sonnet 5 y Haiku 4.5 y no estudia exploración libre (ver `elicitive_ui_2609_23642.md`).
- Sensecape, Graphologue y Luminate son de 2023-2024 y comparten autores (Haijun Xia). Sensecape es UIST 2023, no CHI 2024 (ver `papers_hci_ml_2023_2026.md`).
- Google dynamic view se publicó el 18-11-2025 y el blog reconoce latencia de "un minuto o más" y errores ocasionales.
- Infinite Craft guarda cada combinación para que sea igual para todos; el dato es de 2024.
- El paper de Deng, Brucks y Toubia (arXiv 2602.20408) indica que sesiones independientes de LLM convergen en temas parecidos: riesgo directo para un lienzo que se desplaza solo.
- Corrección a la primera ronda: no he encontrado un paper de ACL 2025 que use una red de temas para brechas de conocimiento; el más cercano es de IJCNLP-AACL 2025 sobre preguntas curiosas.

### Referentes nuevos (8)
| # | Referencia | Por qué está cerca | Enlace |
|---|---|---|---|
| 1 | Sensecape (UIST 2023) | Niveles de abstracción en lienzo con LLM | https://arxiv.org/abs/2305.11483 |
| 2 | Graphologue (UIST 2023) | Texto de LLM convertido en diagrama en tiempo real | https://arxiv.org/abs/2305.11473 |
| 3 | Luminate (CHI 2024) | Dimensiones generadas para ordenar respuestas | https://arxiv.org/abs/2310.12953 |
| 4 | Pad++ (UIST 1994; JVLC 1996) | Zoom infinito con zoom semántico | https://mrl.cs.nyu.edu/publications/jvlc-96-pad/jvlc-96-pad.pdf |
| 5 | Infinite Craft (2024) | Mesa de combinación con resultados guardados | https://en.wikipedia.org/wiki/Infinite_Craft |
| 6 | Obsidian Canvas | Lienzo infinito con notas y web | https://obsidian.md/help/plugins/canvas |
| 7 | Ink & Switch, malleable software (2025) | Herramientas que el usuario adapta | https://www.inkandswitch.com/essay/malleable-software/ |
| 8 | Google Generative UI (dynamic view) | UI generada por consulta, con latencia | https://research.google/blog/generative-ui-a-rich-custom-visual-interactive-user-experience-for-any-prompt/ |

### Conclusiones que tocan las cinco formas
1. Lo terminado cierra las alternativas (Elicitive UIs) y lo que se muestra a medio hacer invita a cambiar: refuerza la sustitución en el sitio y la mesa de objetos con piezas sin acabar.
2. La repetición aparece en varios trabajos de 2026 (ideación independiente y multiagente): afecta sobre todo al lienzo que se desplaza solo y al zoom sin memoria de lo abierto.
3. La latencia de generación (Google dice "un minuto o más") y el hecho de que los sistemas GenUI casi no cambian tras crearse (arXiv 2612.10732) empujan hacia formas que regeneran solo una parte y cachean lo ya generado, como hace Infinite Craft.

### Sin verificar (segunda ronda)
- Monogram: no encontrado. Un "live demo" de Gemini con sistema operativo: no encontrado.
- Wordcraft, Miller columns, Roam sidebar, Prezi, Raskin: sin revisar o sin fuente primaria.
- Precios de tldraw computer, Heptabase, Kosmik y Flora.
- Serendipia 2024-2025: no hay revisión encontrada; la de 2020 es la más reciente localizada.

### Contradicciones (segunda ronda)
- Sensecape: venue y autores de la pregunta frente a la fuente (UIST 2023; Suh, Min, Palani, Xia).
- Imagine with Claude: alcance y canal según la fuente (vista previa de cinco días para Max frente a beta en el chat de 2026).
- Luminate: 8 participantes en la v1 del preprint frente a 14 en CHI 2024.

### Fuentes
Numeradas dentro de cada fichero nuevo.
