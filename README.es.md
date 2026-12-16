<p align="center">
  <img src="assets/logo.svg" alt="Kolmi" width="104">
</p>

<h1 align="center">Kolmi</h1>

<p align="center">
  <strong>Apuntes compartidos para una clase. Cada uno deja los suyos; cada noche, una IA los convierte en páginas de estudio que la clase puede leer y consultar.</strong>
</p>

<p align="center">
  Para una clase, en su propio servidor. Aprende en colmena.
</p>

<p align="center">
  <a href="docs/idea.md"><img src="https://img.shields.io/badge/Docs-Leer-2563eb?style=flat-square&logo=readthedocs&logoColor=white" alt="Documentación de Kolmi"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/Licencia-MIT-f59e0b?style=flat-square&logo=opensourceinitiative&logoColor=white" alt="Licencia MIT"></a>
</p>

<p align="center">
  <a href="https://kolmi.es">Web</a> ·
  <a href="#ponerlo-en-marcha">Ponerlo en marcha</a> ·
  <a href="README.md">English</a>
</p>

<p align="center">
  <img src="assets/readme/before-after.es.png" alt="Notas sueltas de dos estudiantes a la izquierda y la página compartida generada con ellas a la derecha" width="100%">
</p>

## Cómo funciona

Cada estudiante deja sus notas con sus palabras: texto suelto, fragmentos de código o archivos. En el horario que fija un admin de la clase, una pasada diaria convierte lo nuevo en las páginas compartidas:

1. **Portero:** lee cada nota pendiente, quita nombres y datos personales, descarta lo que no aporta y decide a qué página va (existente o nueva). Cada decisión queda registrada.
2. **Agente de notas:** integra el material nuevo en el Markdown de la página sin perder lo que ya estaba.
3. **Agente web:** maqueta la página con diagramas, tablas, gráficas, recorridos paso a paso y simuladores interactivos.

| | Nota en bruto | Página compartida |
|---|---|---|
| **Quién la ve** | Solo su autor y los admins | Toda la clase |
| **Formato** | Texto libre, Markdown y archivos adjuntos | Página estructurada con diagramas, tablas, gráficas y piezas interactivas |
| **Datos personales** | Lo que hayas escrito | Eliminados antes de publicar |

<p align="center">
  <img src="assets/readme/page.es.png" alt="Una página compartida en Kolmi con un pipeline interactivo de CI/CD y puntos clave" width="720">
</p>

## Qué incluye

### IA dentro de la nota

<img src="assets/readme/note-ai.gif" alt="Al pulsar Ctrl+Intro en una nota, una línea se convierte en título, resumen y diagrama" width="380" align="right">

Pulsa <kbd>Ctrl</kbd> + <kbd>Intro</kbd> en una línea o selección mientras tomas apuntes en clase:

- **Si es una pregunta:** se sustituye en el sitio por apuntes limpios sobre ese tema.
- **Si son tus propios apuntes:** se conservan tal cual y reciben debajo un diagrama, una tabla, pasos o un simulador interactivo.

<br clear="right">

### Chat con los apuntes

El chat responde a partir de las páginas de la clase y cita las fuentes que ha usado. También puede actuar en tu nombre: crear o editar una nota o, si eres admin, gestionar páginas, el horario y los usuarios. Todo cambio se propone primero en una tarjeta y solo se ejecuta cuando lo confirmas. Más en [docs/chat.md](docs/chat.md).

<p align="center">
  <img src="assets/readme/chat.es.png" alt="Respuesta del chat citando su página fuente y tarjeta de propuesta esperando confirmación" width="680">
</p>

### Conecta tu propia IA (MCP) y herramientas de clase

| Conecta tu propia IA (MCP) | Para el día a día de la clase |
|---|---|
| Kolmi incluye un servidor MCP. Desde **Ajustes → Conecta tu IA**, genera un token para Claude Code, Gemini CLI, Codex CLI o cualquier cliente compatible.<br><br>Tu asistente puede leer el árbol de la clase, cruzarlo con material externo (como Moodle o GitHub) y dejar notas o actualizar páginas con tu rol. Más en [docs/mcp.md](docs/mcp.md). | • **Apuntes en directo:** comparte lo que escribes durante una clase en tiempo real ([docs/live-notes.md](docs/live-notes.md)).<br>• **Horario:** cuadrícula semanal editable arrastrando los bloques.<br>• **Descargas y exportación:** adjunta archivos a notas y páginas, o descarga cualquier sección en Markdown (para guardarla o subirla a NotebookLM).<br>• **Autohospedado:** una instancia por clase, sin cuenta de profesor, interfaz en español e inglés construida con [elastic-ui](https://github.com/JoseEstevez520/elastic-ui). |

## Ponerlo en marcha

Necesitas un proyecto de Supabase (sirve el plan gratis) y una clave de cualquier modelo compatible con OpenAI (DeepSeek por defecto).

1. Ejecuta el instalador. Pide los valores de Supabase y del modelo, prepara el código de la clase y el enlace de configuración, escribe los ficheros `.env` y arranca la app con Docker. Las migraciones de la base de datos se aplican antes:

   ```bash
   python3 scripts/setup.py
   ```

2. Abre el enlace de configuración que imprime y regístrate. Esa cuenta será la admin. Dale a la clase el código.
3. En la página Clase del admin, pulsa **Comprobar**. Si marca Confirmar correo, desactívalo en Supabase Auth y vuelve a comprobar.

Para desarrollar sin Docker, arranca el backend y la web a mano. El backend empieza con `python -m app.migrate` y luego `uvicorn app.main:app --reload`; la web con `npm run dev` dentro de `frontend/`. Los dos pasos, con las migraciones y la comprobación, están en [backend/README.md](backend/README.md).

El despliegue con Docker y la programación de la pasada diaria están en [backend/README.md](backend/README.md). El trabajo pendiente está en [ROADMAP.md](ROADMAP.md).

## Documentación

La documentación detallada está en inglés:

| Tema | Documento |
|---|---|
| Idea y agentes | [docs/idea.md](docs/idea.md), [docs/page-format.md](docs/page-format.md) |
| Funciones, acciones y herramientas | [docs/features.md](docs/features.md), [docs/tools.md](docs/tools.md), [docs/chat.md](docs/chat.md), [docs/live-notes.md](docs/live-notes.md) |
| Servidor MCP | [docs/mcp.md](docs/mcp.md) |
| Autenticación, privacidad y pruebas | [docs/authentication.md](docs/authentication.md), [docs/privacy.md](docs/privacy.md), [docs/testing.md](docs/testing.md) |
| Marca y landing pública | [docs/brand-tone.md](docs/brand-tone.md), [docs/brand-visuals.md](docs/brand-visuals.md), [landing/README.md](landing/README.md) |

## Licencia

Código abierto bajo la [licencia MIT](LICENSE). Los problemas de seguridad se comunican según [SECURITY.md](SECURITY.md).
