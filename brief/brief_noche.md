---
tipo: brief
fecha: 2026-12-16
tags: [kolmi, explorar, agentes, vps]
---

# Encargo de la noche: modo Explorar de Kolmi

Eres el orquestador (Claude Opus) en el VPS. Construyes el **modo Explorar** de Kolmi de principio
a fin. Tienes libertad: investigas, decides, y si más tarde ves que una decisión era mala, la
cambias. Jose no estará: no le preguntes nada; decide y deja escrito por qué.

## Lo que tienes adjunto

En la rama `explore/brief` de GitHub, carpeta `brief/` (`git fetch origin explore/brief`).

- `explore.md`: el concepto y las decisiones tomadas (va a `docs/explore.md` del repo; puede que
  `main` de GitHub aún no lo tenga: inclúyelo en tu primer PR si falta, junto con la entrada del
  ROADMAP "Next: Explore").
- `explorar.html`: prototipos navegables A–J. **J es el elegido** (G + I, mapa por significado con
  zoom semántico, relaciones con tipo, conexiones sugeridas, temas por ver, recorrido con atrás y
  adelante, línea de tiempo y ramas). G/H/I muestran el foco, los gestos, el campo de texto y la
  personalización. A–F son descartes (ver `explore.md`).
- `_resumen.md`, `papers_hci_ml_2023_2026.md`, `espacios_e_interfaces_espaciales.md`,
  `elicitive_ui_2609_23642.md`, `monid.md`: la investigación hecha (estado del arte, papers,
  Monid).

## Plazo

Explorar compite por el premio **Best Use of Monid** (1.500 $) de Burn The Chat, sumado a la
candidatura de Kolmi en Application. La candidatura se puede editar hasta el **21 de diciembre a
las 08:59 CET** y necesita un vídeo demo. Prioriza que el núcleo con Monid funcione y se pueda
grabar antes del 20 de diciembre; lo demás después.

## Decisiones ya tomadas (no las reabras)

- Herramienta de exploración, no tutor: ni preguntas de control, ni progreso, ni camino marcado.
- Pantalla propia en la barra lateral; empieza con un campo libre ("What do you want to learn
  today?"), sin sugerencias.
- Foco (vista generada completa, que se sustituye en el sitio) + mapa J que se aleja y se acerca.
  No lineal.
- Interacción mayoritariamente por clics y gestos naturales (seleccionar y modificar, arrastrar,
  rueda o pellizco para salir al mapa, movimiento continuo e interrumpible), con un campo de texto
  fijo abajo en el centro (estilo Monogram) que actúa sobre lo que hay en foco. La respuesta siempre
  es UI.
- Personalización: un ajuste inicial ligero y preferencias que surgen al explorar (Elicitive UI).
- La sesión (mapa y recorrido) se guarda para quien la hizo; no se comparte ni escribe en las notas.
- Ordenador primero.
- Vistas generadas en OpenUI Lang sobre el catálogo de elastic-ui, con el **modelo web actual** del
  proyecto (el mismo que escribe las páginas). Hazlo configurable para cambiarlo después.
- Material externo con las herramientas de **Monid** (MCP `https://mcp.monid.ai/v1` o REST), con la
  clave en `MONID_API_KEY` del `.env` (nunca en git). Qué herramienta usar lo decide el agente en
  cada momento: libre. La clave puede no estar aún esta noche: integra Monid igualmente detrás de la variable y
  pruébalo con respuestas simuladas; sin clave en producción, la funcionalidad se apaga limpiamente.
- Coste y límites: abierto; deja un punto de control y anótalo.

## Lo que decides tú

- **El alcance y el orden.** Antes de construir, investiga UX: lee papers y referentes (los
  adjuntos y más), sobre todo cuántos gestos y señales poner sin que estorben, cómo arranca un tema
  (amplitud, profundidad o según el ajuste), descubribilidad de gestos y latencia percibida. Deja la
  investigación como un doc en `docs/` y decide a partir de ella.
- Arquitectura: agentes (orquestador de la vista, agente de UI, herramientas), streaming,
  latencia (esqueleto, precarga de los clics probables, caché, regenerar solo lo que cambia), ML
  (embeddings para colocar y no repetir, relaciones con tipo, huecos, conexiones sugeridas).

## Reglas del repo (léelas: `AGENTS.md`, `frontend/design.md`, `docs/tools.md`)

- Cada funcionalidad es una acción del registro (`backend/app/actions/`), pasando por `invoke`.
- Agentes con el SDK de OpenAI y su propio bucle.
- Cambios de base de datos: migración nueva en `supabase/migrations/` + `supabase/schema.sql`.
- Las piezas de UI que falten se construyen en **elastic-ui** (sus reglas), se publican y se
  sube la versión empaquetada en `frontend/vendor/`. Tienes permiso para publicar.
- UI mínima, todo en inglés en el repo, sin nada personal ni de esta instancia.
- Tests del backend y `npm run build` en `frontend/` antes de cada PR.

## Cómo trabajas

- Tú orquestas; el trabajo largo va a subagentes **DeepSeek** (V4.1 Flash por OpenCode). Otro
  modelo solo si hace falta visión (comprobar capturas de UI); dilo cuando lo hagas.
- Ramas y **PRs por fase, sin fusionar nunca a `main`** (kolmi.es se despliega solo desde `main`).
  Commits pequeños y frecuentes, empujados a su rama, para poder volver atrás.
- Sigue hasta terminar o hasta quedarte sin cupo.

## No pares, pero piensa

- No te detengas al terminar una fase: sigue con la siguiente, y cuando lo previsto esté hecho,
  mejora lo que hay (pulido, latencia, ML, pruebas). Jose quiere volver y encontrar mucho hecho.
- **Cada fase (o cada ~2 horas), para a reflexionar:** mira lo construido (capturas incluidas),
  compáralo con `explore.md`, la investigación y J, y pregúntate si algo debe cambiar. Si sí,
  cámbialo y anota por qué.

## Diario con imágenes

Lleva un diario en una rama propia, `explore/journal`, que nunca se fusiona: `JOURNAL.md` y una
carpeta `shots/`. Tras cada avance o reflexión, añade una entrada corta (hora, qué hiciste, qué
decidiste y por qué, qué sigue) con capturas de lo que se ve, y haz commit y push en el momento.
Así Jose lo puede ver en GitHub aunque te quedes sin cupo a mitad.

## Al acabar

Un resumen corto (una página) en el último PR o en un issue: qué se hizo, qué decidiste y por qué,
qué falta y qué tiene que decidir Jose.
