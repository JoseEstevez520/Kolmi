---
tipo: investigacion
fecha: 2026-12-15
tags: [kolmi, explorar, paper, genui, elicitacion]
---

# Elicitive User Interfaces (arXiv 2609.23642)

Consultado el 2026-12-15. Texto leído entero (PDF convertido con `pdftotext`). Es un preprint v1 con plantilla sin rellenar (nombre de conferencia y DOI de marcador), así que puede cambiar al publicarse.

## Hechos clave
- Título: "Elicitive User Interfaces: Designing How Users Shape Generative Interfaces". Autores: Eunhye Kim y Bryan Min (igual contribución), Haijun Xia (UC San Diego) y Juho Kim (KAIST). Enviado el 20 de septiembre de 2026, cs.HC [1][2].
- Propone que la interfaz generada incorpore por sí misma técnicas para sacar preferencias (EUI), adaptadas al usuario, la tarea y la interfaz.
- Espacio de diseño de seis ejes: fidelidad, saliencia, cantidad, frecuencia, asertividad y colocación (figura 3 del paper).
- Sonda "Ditto": 12 técnicas implementadas (aclaración, plan en texto, boceto lo-fi, marca de duda, alternativas, panel editable, entre otras).
- Pipeline en cuatro pasos: restricciones de la tarea, decisiones a elicitar y su posición en los ejes, validación y render, y retirada de la elicitación cuando se responde.
- Modelos según el paper: Claude Sonnet 5 para generar y modificar la interfaz; Claude Haiku 4.5 para detectar decisiones y posicionarlas.
- Estudio 1 (N=12, 36 sesiones de unos 120 min en total): 330 marcas de elicitación, 139 usadas (42%). Del total de preferencias valoradas (n=169), el 63% "emergieron al ver la marca" más que estar ya formadas.
- Estudio 2 (despliegue de 3 días, N=3, 6-7 sesiones por persona): las preferencias sobre tipo de elicitación se estabilizaron pronto; los participantes prefirieron controlar un perfil con deslizadores (seis ejes) antes que marca a marca.
- Límites que señalan los propios autores: no miden calidad de tarea ni decisiones; N pequeño; y su análisis de estabilidad de preferencias de interfaz no es significativo (p entre .057 y .64).

## Cómo encaja con Explorar
- El paper trabaja con chat a interfaz y con tareas de aprendizaje, escritura y planificación. No estudia navegación espacial ni exploración libre por clics; eso hay que tomarlo como hueco, no como resultado.
- Su hallazgo de que el acabado visual cierra la imaginación (el usuario no pide cambios a una interfaz "terminada") toca directamente la fidelidad de las formas de espacio: lo que se muestra a medio hacer invita a mover o combinar.
- La marca que sitúa la alcance de un cambio ("colocación") es parecida a la pregunta de Explorar sobre qué parte del espacio se transforma al hacer clic en "replace in place" o en la mesa de objetos.
- Dato útil para las formas: la opción "alternativas" fue la que más usuarios pidieron ver más (9 peticiones de más, 0 de menos) y la pregunta con trazo ondulado la que más pidieron quitar (6 de 11 votos).

## Contradicciones
- La página arXiv describe "two user studies with a design probe". El texto añade un estudio formativo (N=10) que no es un user study propiamente dicho. No es contradicción de datos, solo de conteo.
- Google afirma en su blog que la generación "a veces tarda un minuto o más". Este paper no mide latencia; no hay contradicción, pero tampoco dato de tiempo para la ronda.

## Sin verificar
- Que los modelos citados (Claude Sonnet 5, Claude Haiku 4.5) sean los que realmente se usaron: es lo que dice el paper y no lo he comprobado fuera.
- Código y material suplementario (la sonda Ditto): el paper los menciona, no los he revisado.
- La versión final publicada en una conferencia: no encontrada.

## Fuentes
1. https://arxiv.org/abs/2609.23642 (consultado 2026-12-15; página arXiv, v1, 20 sep 2026)
2. https://arxiv.org/pdf/2609.23642 (consultado 2026-12-15; texto completo, v1)
