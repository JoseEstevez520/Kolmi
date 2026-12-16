---
tipo: investigacion
fecha: 2026-12-15
tags: [kolmi, explorar, papers, hci, ml, sensemaking, curiosidad]
---

# Papers de valor para el modo Explorar (2023-2026)

Consultado el 2026-12-15. Cada paper tiene su aporte, lo que cubre para Explorar y su enlace. Lo que no he leído completo va marcado.

## Hechos clave
- Sensecape (UIST 2023) y Graphologue (UIST 2023) son de la misma línea de investigación que Luminate (CHI 2024); Haijun Xia firma los tres [1][2][3]. Sensecape es UIST 2023, no CHI 2024, y sus autores son Suh, Min, Palani y Xia, no Chang y Kim [1].
- Co-STORM (EMNLP 2024) es el paper más cercano a un mapa que crece mientras el usuario observa [4].
- Elicitive UIs (arXiv 2609.23642) aporta un espacio de seis ejes para elicitar preferencias; está resumido en su propio fichero [5].
- Ideación con LLM: varios trabajos de 2026 muestran que las sesiones independientes convergen en temas parecidos y que el problema depende de la estructura de interacción, no solo del modelo [6][7].
- Curiosidad: el marco clásico (Loewenstein, 1994) la sitúa en el hueco de información. Hay trabajo de 2025-2026 sobre preguntas curiosas en LLM, pero no encontré ninguno sobre redes de temas en ACL 2025 [8][9].
- Forrajeo de información (Pirolli y Card, 1999): la gente sigue el "olor" de la información y cambia de fuente cuando deja de aumentar [10].

## Tabla de papers

| # | Paper | Año / venue | Aporte en una línea | Qué tomar para Explorar | Enlace |
|---|---|---|---|---|---|
| 1 | Sensecape (Suh, Min, Palani, Xia) | 2023, UIST | Exploración multinivel con LLM en un lienzo; más temas y estructura jerárquica en estudio intra-sujeto | Niveles de abstracción como forma de bajar y subir en el espacio | [1] |
| 2 | Graphologue (Jiang, Rayan, Dow, Xia) | 2023, UIST | Convierte la respuesta de texto en un diagrama nodo-enlace en tiempo real | Un texto que se vuelve mapa sin cambiar de pantalla | [2] |
| 3 | Luminate (Suh, Chen, Min, Li, Xia) | 2024, CHI | Primero propone dimensiones y después ordena las respuestas en ellas | Ejes como forma de explorar el espacio y evitar fijarse en la primera respuesta | [3] |
| 4 | Co-STORM (Jiang, Shao, Ma, Semnani, Lam) | 2024, EMNLP | Agentes conversan y el usuario observa o interviene; mapa jerárquico que se actualiza | Preguntas que surgen de los propios agentes, para descubrir lo que no se sabía preguntar | [4] |
| 5 | Elicitive UIs (Kim, Min, Xia, Kim) | 2026, arXiv preprint | Seis ejes para elicitar preferencias dentro de la UI generada | Cuándo y cuánto preguntar al clic; el acabado visual cierra las alternativas | [5] |
| 6 | Generative Interfaces for Language Models | 2025, arXiv 2508.19227 | Sustituir el texto del chat por UI generada; comparación por pares con juez LLM | Cómo evaluar una UI generada. Aviso: el juez LLM tuvo 69,0% de acuerdo con humanos y sesgo de longitud | [11] |
| 7 | Ideación y homogenización (Deng, Brucks, Toubia) | 2026, arXiv 2602.20408 | Sesiones independientes de LLM convergen en temas parecidos; combinar estrategias da más diversidad | Riesgo de repetición en un lienzo que se desplaza solo o en un zoom sin memoria | [6] |
| 8 | Information gap (Loewenstein) y forrajeo (Pirolli y Card) | 1994 y 1999 | La curiosidad nace de un hueco de conocimiento; el forrajeo sigue el olor de la información | Marco base para elegir el siguiente nodo: lo que está cerca y aún no abierto | [8][10] |

## Otros papers (menos centrales)
- GenUI: definición y espacio de diseño (Pott et al. y 50 coautores, incluidos Eunhye Kim y Juho Kim), arXiv 2612.10732, 7-12-2026. Revisión sistemática: la mayoría de sistemas prioriza eficiencia y cambia poco una vez generada la interfaz [12].
- GenUI: los LLM como generadores de UI efectivos (arXiv 2604.09577): preferencia humana frente a markdown; publica el conjunto PAGEN [13].
- Diversidad multiagente: Chen et al., arXiv 2604.18005: el colapso en ideación depende de la estructura de interacción; proponen mantener independencia y desacuerdo [7].
- Curiosidad en LLM: "Evaluating curiosity in LLMs", ACL 2026 Findings: los modelos muestran más deseo de aprender pero eligen de forma conservadora [9].
- Pregunta curiosa: Javaji y Zhu, IJCNLP-AACL 2025 (no ACL 2025), arXiv en aclanthology 2025.ijcnlp-long.126 [14].
- Prerrequisitos: LECDPR, IJCAI 2026: predice relaciones de prerrequisito con embeddings de LLM. No hace rutas de aprendizaje [15].
- Talk2Data (2021): lenguaje natural para análisis visual exploratorio con descomposición de preguntas [16]. Versión 2025 distinta: arXiv 2511.18405 [17].
- Serendipia: la revisión sistemática más sólida que encontré es de 2020 (JCST) [18]. No hay revisión de 2024-2025 en la búsqueda.

## Contradicciones
- Sensecape: la pregunta de la ronda decía CHI 2024 con Chang y Kim como autores. La fuente dice UIST 2023 y Suh, Min, Palani y Xia [1]. Se mantiene la versión de la fuente.
- Luminate: la versión 1 del preprint tenía 8 participantes; la versión final de CHI 2024 tiene 14 escritores profesionales [3]. Son versiones distintas del mismo paper.
- Co-STORM: los porcentajes de preferencia (70% frente a un buscador, 78% frente a un RAG) salen de una búsqueda que cita el arXiv. No los comprobé en el PDF [4].
- Imagine with Claude: sobre el alcance y el canal hay versiones distintas (ver ficha de espacios).

## Sin verificar
- Sensecape, Graphologue y Luminate: leídos solo como resúmenes de búsqueda; no abrí los PDF completos.
- Co-STORM: porcentajes de preferencia no confirmados en el paper.
- Wordcraft: sin fuente primaria en esta ronda.
- Talk2Data 2025 (arXiv 2511.18405) y "PromptCanvas" (CHI EA 2025): solo título y resumen de búsqueda.
- Paper de "red de temas" en ACL 2025 para brechas de conocimiento: no encontrado. El más cercano es el de curiosidad de IJCNLP-AACL 2025 [14].
- Serendipia 2024-2025: no hay revisión encontrada; la de 2020 es la más reciente localizada [18].
- Los papers 6 y 7 de la tabla y los de la sección "Otros" son preprints de arXiv: no he podido confirmar publicación en venue revisado.

## Fuentes
1. Sensecape, arXiv 2305.11483, UIST 2023: https://arxiv.org/abs/2305.11483 y https://sensecape.github.io (consultado 2026-12-15)
2. Graphologue, arXiv 2305.11473, UIST 2023: https://arxiv.org/abs/2305.11473 (consultado 2026-12-15)
3. Luminate, arXiv 2310.12953, CHI 2024: https://arxiv.org/abs/2310.12953 y https://luminate-research.github.io (consultado 2026-12-15)
4. Co-STORM, arXiv 2408.15232, EMNLP 2024: https://arxiv.org/abs/2408.15232 (consultado 2026-12-15)
5. Elicitive UIs, arXiv 2609.23642: https://arxiv.org/abs/2609.23642 (consultado 2026-12-15)
6. Deng, Brucks y Toubia, arXiv 2602.20408: https://arxiv.org/abs/2602.20408 (consultado 2026-12-15)
7. Chen et al., arXiv 2604.18005: https://arxiv.org/pdf/2604.18005.pdf (consultado 2026-12-15)
8. Loewenstein (1994), "The Psychology of Curiosity", Psychological Bulletin 116(1): referencia citada en https://www.cmu.edu/dietrich/sds/docs/golman/Information%20Gaps--Golman%20and%20Loewenstein.pdf (consultado 2026-12-15; solo se vieron resúmenes)
9. "Evaluating curiosity in LLMs", ACL 2026 Findings: https://aclanthology.org/2026.findings-acl.1954.pdf (consultado 2026-12-15)
10. Pirolli y Card (1999), "Information foraging", Psychological Review 106(4): https://doi.org/10.1037/0033-295X.106.4.643 (consultado 2026-12-15; referencia y no el texto)
11. "Generative Interfaces for Language Models", arXiv 2508.19227: https://arxiv.org/abs/2508.19227 (consultado 2026-12-15)
12. "Generative User Interfaces: A Definition and Design Space", arXiv 2612.10732: https://arxiv.org/abs/2612.10732 (consultado 2026-12-15)
13. "Generative UI: LLMs are Effective UI Generators", arXiv 2604.09577: https://arxiv.org/abs/2604.09577 (consultado 2026-12-15)
14. Javaji y Zhu, IJCNLP-AACL 2025: https://aclanthology.org/2025.ijcnlp-long.126 (consultado 2026-12-15)
15. LECDPR, IJCAI 2026: https://www.ijcai.org/proceedings/2026/567 (consultado 2026-12-15)
16. Talk2Data, arXiv 2107.14420: https://arxiv.org/pdf/2107.14420 (consultado 2026-12-15)
17. Multimodal conversational agent for tabular data, arXiv 2511.18405: https://arxiv.org/pdf/2511.18405 (consultado 2026-12-15)
18. "Serendipity in Recommender Systems: A Systematic Literature Review", JCST 2020: https://jcst.ict.ac.cn/EN/10.1007/s11390-020-0135-9 (consultado 2026-12-15)
