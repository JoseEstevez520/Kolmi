---
tipo: investigacion
fecha: 2026-12-15
tags: [kolmi, explorar, aprendizaje, genui, investigacion]
---

# Aprendizaje autodidacta y UI generativa

Consultas hechas el 2026-12-15.

## Hechos clave
- Google Dynamic view (Gemini): el modelo escribe una interfaz HTML/CSS/JS completa para cada consulta. Google lo publicó el 2025-11-18 y reconoce que "puede tardar un minuto o más" y que hay "inexactitudes ocasionales".
- Google publica un paper de 2026-09-16 sobre simulaciones interactivas generadas con su UI generativa, con revisión de educadores (fuente de búsqueda, no leída completa).
- Khanmigo cobra 4 USD/mes o 44 USD/año para alumnos y familias; el profesorado es gratis. La página no indica moneda ni país.
- ChatGPT Study Mode salió el 2025-07-29 y se activa desde el menú de herramientas; hace preguntas de una en una y da feedback.
- Claude tiene un modo "Learning" desde abril de 2025 (Claude for Education), extendido después a todos los usuarios según prensa; no encontré fecha exacta de la extensión.
- Learn Your Way (Google Research) transforma un libro de texto en guías con quiz, diapositivas narradas, audio y mapas mentales. Google afirma +11 puntos en un test de retención a largo plazo frente a un lector digital estándar.
- Vercel AI SDK RSC (streamUI) está marcado como experimental; Vercel recomienda AI SDK UI para producción.
- Thesys C1 es una API de UI generativa con un sistema de componentes llamado Crayon.

## Tabla

| Producto | Qué hace | Interacción | Precio / abierto | Enlace |
|---|---|---|---|---|
| Gemini Dynamic view | UI interactiva por consulta | Interfaz completa generada por respuesta | Experimento (2025-11); estado 2026 sin verificar | https://research.google/blog/generative-ui-a-rich-custom-visual-interactive-user-experience-for-any-prompt/ |
| Learn Your Way (Google) | Libro de texto convertido en varias representaciones | Quiz por sección, audio, diapositivas, mapas mentales | Investigación; sin precio | https://research.google/blog/learn-your-way-reimagining-textbooks-with-generative-ai/ |
| ChatGPT Study Mode | Modo de aprendizaje que no da la respuesta directa | Chat con preguntas una a una | Incluido en ChatGPT según ayuda de OpenAI (planes exactos sin verificar) | https://help.openai.com/en/articles/11780217-using-study-mode-in-chatgpt |
| Claude learning mode | Modo que pide al alumno que piense | Chat con estilo "Learning" | Incluido en Claude (plan exacto sin verificar) | Sin enlace oficial verificado (ver prensa en fuentes) |
| Khanmigo | Tutor socrático de Khan Academy | Chat guiado | 4 USD/mes o 44 USD/año; no abierto | https://khanmigo.ai/pricing |
| Oboe | Crea un curso a partir de un tema y sugiere temas relacionados | Cursos con lectura, audio y quiz; recomendación de temas | Sin cifras verificadas; web oficial devolvió 403 | https://www.techradar.com/ai-platforms-assistants/gemini/oboe-just-launched-its-an-ai-powered-platform-that-helps-you-learn-anything (fuente secundaria) |
| Thesys C1 | API de UI generativa con componentes Crayon | Componentes generados desde el modelo | Plan gratuito y planes de pago según agregadores (contradicción abajo); no abierto | https://docs.thesys.dev/api-reference/models-and-compatibility |
| Vercel AI SDK (RSC / UI) | Librería para UI generada en streaming | Herramientas que devuelven componentes | Abierto (licencia no revisada) | https://ai-sdk.dev/docs/reference/ai-sdk-rsc/stream-ui.md |

## Sin verificar
- Gemini Dynamic view: no sé si sigue siendo experimento a diciembre de 2026.
- Oboe: no encontré la palabra "cards" en ninguna fuente; la interacción por tarjetas no está confirmada.
- Claude learning mode: fecha exacta de la extensión a todos los usuarios no confirmada.
- Synthesis, Brilliant, Duolingo Max, Quizlet, Rember, Speakly, Illuminate, LearnLM como producto para alumnos: no revisados.
- Eficacia de Khanmigo en un ensayo de 2026: sólo aparece en una reseña, no verificado.
- Vercel AI SDK: la API actual de "tool UI parts" no está en las fuentes que obtuve; hace falta leer la documentación actual.

## Contradicciones
- **Thesys**: la documentación oficial dice que el precio depende del modelo y de los tokens; un agregador dice que se cobra por llamadas a la API. Fuentes: https://docs.thesys.dev/api-reference/models-and-compatibility y https://toolradar.com/tools/thesys/pricing
- **Thesys planes**: un agregador da Build 49 USD/mes (25K llamadas) y Grow 499 USD/mes (500K); otro dice "desde 49 USD/mes" con overage. No verificado en web oficial.
- **Khanmigo**: la ayuda de Khan Academy indica 4 USD/mes sólo en EE. UU.; la página de precios no menciona país. Fuentes: https://support.khanacademy.org/hc/tr/articles/25921448458893 y https://khanmigo.ai/pricing
- **Khanmigo, eficacia**: una reseña dice que un ensayo de 2026 iguala a práctica sola; no encontré el ensayo.

## Fuentes
1. Google Research, "Generative UI: a rich, custom, visual interactive user experience for any prompt". https://research.google/blog/generative-ui-a-rich-custom-visual-interactive-user-experience-for-any-prompt/. Publicada 2025-11-18 (según la página consultada). Consultada 2026-12-15.
2. Google, "Learning interactives" (PDF). https://services.google.com/fh/files/misc/learning_interactives.pdf. Fecha 2026-09-16 según búsqueda; no leída completa.
3. Google Research, "Learn Your Way". https://research.google/blog/learn-your-way-reimagining-textbooks-with-generative-ai/. Consultada 2026-12-15 (vía búsqueda).
4. OpenAI, "Using study mode in ChatGPT" (ayuda). https://help.openai.com/en/articles/11780217-using-study-mode-in-chatgpt. Consultada 2026-12-15 (vía búsqueda). Lanzamiento 2025-07-29 según la misma búsqueda.
5. Khanmigo, precios. https://khanmigo.ai/pricing. Consultada 2026-12-15.
6. Khan Academy, ayuda sobre precios. https://support.khanacademy.org/hc/tr/articles/25921448458893. Consultada 2026-12-15 (vía búsqueda).
7. Anthropic, Claude for Education y learning mode. https://www.anthropic.com/news/introducing-claude-for-education?hsLang=en. Consultada 2026-12-15 (vía búsqueda); la fecha de la extensión a todos los usuarios viene de prensa (Engadget, VentureBeat), sin fecha exacta.
8. Engadget, "Anthropic brings Claude's learning mode to regular users and devs". https://www.engadget.com/ai/anthropic-brings-claudes-learning-mode-to-regular-users-and-devs-170018471/. Consultada 2026-12-15 (vía búsqueda).
9. TechRadar, "Oboe just launched". https://www.techradar.com/ai-platforms-assistants/gemini/oboe-just-launched-its-an-ai-powered-platform-that-helps-you-learn-anything. Consultada 2026-12-15 (vía búsqueda).
10. Oboe, web oficial. https://oboe.com. Devolvió HTTP 403 el 2026-12-15.
11. Thesys, modelos y compatibilidad. https://docs.thesys.dev/api-reference/models-and-compatibility. Consultada 2026-12-15 (vía búsqueda).
12. Toolradar, precios de Thesys. https://toolradar.com/tools/thesys/pricing. Consultada 2026-12-15 (vía búsqueda). Terceros.
13. Vercel, AI SDK RSC, streamUI. https://ai-sdk.dev/docs/reference/ai-sdk-rsc/stream-ui.md. Consultada 2026-12-15 (vía búsqueda).
