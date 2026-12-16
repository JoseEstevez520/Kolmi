---
tipo: investigacion
fecha: 2026-12-15
tags: [kolmi, explorar, ml, papers, investigacion]
---

# ML y papers para el modo Explorar

Consultas hechas el 2026-12-15. Búsqueda en fuentes de arXiv, AAAI, IJCAI y ACL vía buscador; no leí los papers completos salvo que se diga.

## Hechos clave
- Predicción de prerrequisitos con embeddings de LLM: LECDPR (IJCAI 2026) fusiona embeddings de conceptos generados por un LLM con embeddings relacionales concepto-documento usando aprendizaje contrastivo.
- KnowLP / EDU-GraphRAG (arXiv 2506.22303; versión AAAI 2026): construye grafos de prerrequisitos y de similitud de forma automática, con un módulo que usa TextGrad para reducir alucinaciones.
- Un paper de 2025 (arXiv 2507.18479) compara prerrequisitos predichos por LLM con conceptos definidos por expertos; sólo leí la introducción.
- Knowledge tracing: hay surveys de 2025 (taxonomía de LLM en KT, ITS 2025; survey de KT con pérdidas avanzadas, arXiv 2504.15163). No encontré un survey de 2026 de esa línea.
- Curiosidad sobre texto: un trabajo ACL 2025 modela la curiosidad del lector como brecha semántica en la red de temas del texto (arXiv 2506.11095, v2 de 2025-09-11).
- Foraje de información aplicado al aprendizaje: un arXiv de 2024 adapta el modelo de Kolb a comportamientos de foraje y berrypicking.

## Tabla

| Enfoque | Trabajo | Qué aporta a Explorar | Estado | Enlace |
|---|---|---|---|---|
| Grafo de prerrequisitos con embeddings | LECDPR (IJCAI 2026) | Ordenar subtemas de un mapa | Paper; código no revisado | https://www.ijcai.org/proceedings/2026/0567.pdf |
| Grafo de prerrequisitos y similitud con LLM | KnowLP / EDU-GraphRAG | Construir el mapa de 4-6 nodos y el "siguiente nodo" | Paper AAAI 2026 | https://arxiv.org/abs/2506.22303 |
| Predicción de prerrequisitos zero-shot | arXiv 2507.18479 | Validar si el LLM ordena bien los conceptos | Sólo introducción leída | https://arxiv.org/html/2507.18479v1 |
| Brecha de curiosidad en red de temas | ACL 2025 (arXiv 2506.11095) | Elegir qué nodo ofrecer por "vacío" de conocimiento | Paper; no leído completo | https://arxiv.org/abs/2506.11095v2 |
| Modelo de aprendizaje exploratorio | Kolb + foraje (arXiv 2024) | Marco teórico del recorrido del alumno | Paper; no leído completo | Sin enlace verificado en el resultado |
| Knowledge tracing con LLM | Survey LLM-KT (ITS 2025) | Modelo del alumno (qué sabe) | Survey | https://pure.korea.ac.kr/en/publications/a-comprehensive-survey-andtaxonomy-onlarge-language-model-based-k-2/ |

## Ideas de ML que encajan (para quien decide)
1. Grafo de prerrequisitos con embeddings y contraste, para ordenar los 4-6 nodos (base: LECDPR y KnowLP).
2. Detección de vacíos en la red de temas del tema elegido, para proponer nodos que cubran lo que falta (base: el trabajo de curiosidad ACL 2025 y los grafos de co-ocurrencia de InfraNodus).
3. Recomendación del siguiente nodo con un modelo de conocimiento sencillo sobre lo que el alumno ha abierto (base: knowledge tracing, en su versión ligera).

## Sin verificar
- Los números de rendimiento de LECDPR y KnowLP: no leí las tablas.
- Si hay un paper de 2026 sobre foraje más un modelo de interés del alumno: no encontré ninguno.
- Código disponible para LECDPR y KnowLP: no verificado.
- Eficacia del aprendizaje de Learn Your Way (Google): sólo consta en el comunicado de Google.

## Contradicciones
- No hay contradicciones directas entre fuentes en esta carpeta. Hay una diferencia de enfoque: KnowLP usa LLM para generar el grafo; el trabajo de Kolb no es computacional y no aporta un método.

## Fuentes
1. LECDPR, IJCAI 2026. https://www.ijcai.org/proceedings/2026/0567.pdf. Consultada 2026-12-15 (vía búsqueda); resumen leído en el resultado, no el PDF completo.
2. KnowLP / EDU-GraphRAG, arXiv 2506.22303. https://arxiv.org/abs/2506.22303. Consultada 2026-12-15 (vía búsqueda). Versión AAAI: https://ojs.aaai.org/index.php/AAAI/article/view/38479 (fecha de publicación 2026-03 según la búsqueda).
3. Predicción zero-shot de prerrequisitos, arXiv 2507.18479. https://arxiv.org/html/2507.18479v1. Consultada 2026-12-15 (vía búsqueda); sólo introducción.
4. LLM-KT, survey 2025 (ITS). https://pure.korea.ac.kr/en/publications/a-comprehensive-survey-andtaxonomy-onlarge-language-model-based-k-2/. Consultada 2026-12-15 (vía búsqueda).
5. Survey de KT con pérdidas avanzadas, arXiv 2504.15163. https://arxiv.org/html/2504.15163v1. Consultada 2026-12-15 (vía búsqueda).
6. Curiosidad como brecha de información en redes de temas, arXiv 2506.11095. https://arxiv.org/abs/2506.11095v2. Consultada 2026-12-15 (vía búsqueda).
7. Curiosidad y metacognición, arXiv 2604.25648 (abril de 2026). https://arxiv.org/pdf/2604.25648. Consultada 2026-12-15 (vía búsqueda). Fuera del periodo 2025, sólo como contexto.
8. Google Research, Learn Your Way. https://research.google/blog/learn-your-way-reimagining-textbooks-with-generative-ai/. Consultada 2026-12-15 (vía búsqueda).
