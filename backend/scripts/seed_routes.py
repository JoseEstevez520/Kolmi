"""Create (or update) the «Spring Boot» Route: groups, topics and two pages each.

Run it against an instance on purpose, with the credentials in the environment:

    SUPABASE_URL=... SUPABASE_SERVICE_KEY=... .venv/bin/python scripts/seed_routes.py

It is idempotent: nodes are found by their `route_key` and updated in place. The topic list is the
one place to change when the course changes: the order here is the order of the Route. A page's
text is read from `route_content/<route>/<t|p><n>.md`, the plain-text copy of its component in
`frontend/src/routes-content/` (what the assistant and the search read), so change both together.
A page with no file says it is not written yet.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from supabase import create_client

# (group, [topic titles]) in the order of the Route. The groups follow the ten units of the module,
# each with the topics it needs first, plus a final one for mock exams.
COURSE: list[tuple[str, list[str]]] = [
    (
        "Tema 1 · Introducción",
        [
            "¿Qué es Java?",
            "Qué hace una aplicación web",
            "¿Por qué existe Spring Boot?",
        ],
    ),
    (
        "Tema 2 · Instalación y primer proyecto",
        [
            "El Java que hace falta",
            "El proyecto: Maven y su estructura",
            "Anotaciones",
            "Inyección de dependencias y beans",
        ],
    ),
    (
        "Tema 3 · Controladores y vistas",
        [
            "La ruta y el controlador",
            "Thymeleaf y el Model",
            "Datos en la dirección",
        ],
    ),
    (
        "Tema 4 · Servicios",
        [
            "El servicio",
            "Errores y excepciones propias",
            "Los scopes de un bean",
        ],
    ),
    (
        "Tema 5 · Formularios",
        [
            "Enviar datos: GET y POST",
            "Records",
            "Formularios y DTO",
            "Validación",
            "Ficheros y correo",
        ],
    ),
    (
        "Tema 6 · Modelo y repositorios",
        [
            "Lombok",
            "El repositorio en memoria",
            "Listas y lambdas",
            "Streams de Java",
        ],
    ),
    (
        "Tema 7 · Acceso a datos",
        [
            "Tablas y SQL, lo justo",
            "H2 y JDBC",
            "JPA y las bases de datos",
            "Relaciones entre entidades",
            "Consultas y paginación",
        ],
    ),
    (
        "Tema 8 · Seguridad y control de acceso",
        [
            "Spring Security: usuarios y roles",
            "Permisos por ruta",
        ],
    ),
    (
        "Tema 9 · API Rest",
        [
            "JSON",
            "Controlador REST y códigos de estado",
            "DTO, POST y errores",
        ],
    ),
    (
        "Tema 10 · Producción y testing",
        [
            "Testing",
            "Del proyecto a producción",
        ],
    ),
    (
        "Simulacros",
        [
            "Examen de prueba, en papel",
        ],
    ),
]

# One line under each topic in the index.
TOPIC_DESCRIPTIONS: dict[str, str] = {
    "¿Qué es Java?": "Qué es un programa y qué pasa entre tu texto y la pantalla.",
    "Qué hace una aplicación web": "El navegador pide, la aplicación contesta.",
    "¿Por qué existe Spring Boot?": "Qué te toca sin ayuda y qué te dan hecho.",
    "El Java que hace falta": "Clase, objeto, método, constructor e interfaz.",
    "El proyecto: Maven y su estructura": "Quién trae las librerías y dónde va cada cosa.",
    "Anotaciones": "Las marcas con @ que lee Spring.",
    "Inyección de dependencias y beans": "Quién crea los objetos y cómo te llegan.",
    "La ruta y el controlador": "Quién atiende cada dirección.",
    "Thymeleaf y el Model": "Pasar datos a una página.",
    "Datos en la dirección": "Leer lo que viene en la URL.",
    "El servicio": "Dónde vive la lógica.",
    "Errores y excepciones propias": "Avisar de que algo ha ido mal.",
    "Los scopes de un bean": "Cuántos objetos hay y cuánto duran.",
    "Enviar datos: GET y POST": "Cómo viaja lo que escribe una persona.",
    "Records": "Clases que solo llevan datos.",
    "Formularios y DTO": "Recibir lo que escribe una persona.",
    "Validación": "Comprobar los datos antes de usarlos.",
    "Ficheros y correo": "Subir archivos y enviar mensajes.",
    "Lombok": "Las clases de tus datos, con menos código.",
    "El repositorio en memoria": "Guardar y buscar sin base de datos.",
    "Listas y lambdas": "Colecciones y funciones cortas.",
    "Streams de Java": "Filtrar, transformar y ordenar listas.",
    "Tablas y SQL, lo justo": "Dónde se guardan los datos y cómo se piden.",
    "H2 y JDBC": "Hablar con una base de datos desde Java.",
    "JPA y las bases de datos": "De objetos Java a tablas.",
    "Relaciones entre entidades": "Uno a muchos y muchos a muchos.",
    "Consultas y paginación": "Pedir justo los datos que hacen falta.",
    "Spring Security: usuarios y roles": "Quién entra y como qué.",
    "Permisos por ruta": "Qué puede ver cada rol.",
    "JSON": "El formato en el que responde una API.",
    "Controlador REST y códigos de estado": "Responder datos en vez de páginas.",
    "DTO, POST y errores": "Recibir datos y decir qué ha fallado.",
    "Testing": "Comprobar que la aplicación hace lo que dice.",
    "Del proyecto a producción": "Empaquetar y desplegar.",
    "Examen de prueba, en papel": "Un simulacro como el examen.",
}

ROUTE_KEY = "spring-boot"
NOT_WRITTEN = "Esta página aún no está escrita."
# Where the text of the pages is read from. Set ROUTE_CONTENT_DIR to a folder outside the repository:
# `<dir>/<route>/t1.json` (a page as data: {"blocks": [...]}) and `t1.md` (its plain text, which the
# assistant and the search read).
CONTENT_DIR = Path(os.environ.get("ROUTE_CONTENT_DIR") or Path(__file__).parent / "route_content") / ROUTE_KEY


# SEED_ONLY=t4,p4 loads the data of just those pages: the others keep what they have.
ONLY = {k for k in os.environ.get("SEED_ONLY", "").split(",") if k}


def page_data(letter: str, n: int) -> dict | None:
    """The page as data, if it was written that way."""
    if ONLY and f"{letter}{n}" not in ONLY:
        return None
    path = CONTENT_DIR / f"{letter}{n}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def page_text(letter: str, n: int) -> str:
    """The text of one page, or the note that it is not written yet."""
    path = CONTENT_DIR / f"{letter}{n}.md"
    return path.read_text(encoding="utf-8") if path.exists() else NOT_WRITTEN


def main() -> None:
    url, key = os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_SERVICE_KEY")
    if not url or not key:
        sys.exit("Set SUPABASE_URL and SUPABASE_SERVICE_KEY explicitly: this writes to that instance.")
    client = create_client(url, key)

    def upsert(key_: str, parent_id: int | None, kind: str, route_kind: str, title: str, position: int, **extra) -> int:
        fields = {
            "parent_id": parent_id,
            "kind": kind,
            "route_kind": route_kind,
            "route_key": key_,
            "title": title,
            "position": position,
            "description": extra.pop("description", ""),
            **extra,
        }
        found = client.table("nodes").select("id").eq("route_key", key_).limit(1).execute().data
        if found:
            client.table("nodes").update(fields).eq("id", found[0]["id"]).execute()
            return found[0]["id"]
        return client.table("nodes").insert(fields).execute().data[0]["id"]

    route_id = upsert(
        ROUTE_KEY, None, "section", "route", "Spring Boot", 0,
        description="El curso de DWCS: desde qué es Java hasta una aplicación entera.",
    )
    n = 0
    for g, (group, topics) in enumerate(COURSE, start=1):
        group_id = upsert(f"{ROUTE_KEY}/g{g}", route_id, "section", "group", group, g)
        for topic in topics:
            n += 1
            topic_id = upsert(
                f"{ROUTE_KEY}/s{n}", group_id, "section", "topic", topic, n,
                description=TOPIC_DESCRIPTIONS[topic],
            )
            for kind, letter, position in (("theory", "t", 1), ("practice", "p", 2)):
                label = "teoría" if kind == "theory" else "práctica"
                extra = {}
                if (data := page_data(letter, n)) is not None:
                    extra["route_data"] = data
                upsert(
                    f"{ROUTE_KEY}/{letter}{n}", topic_id, "page", kind, f"{topic}: {label}", position,
                    content_md=page_text(letter, n),
                    **extra,
                )
    print(f"Route «Spring Boot» ready: id {route_id}, {n} topics, {n * 2} pages.")


if __name__ == "__main__":
    main()
