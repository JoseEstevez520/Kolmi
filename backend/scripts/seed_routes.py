"""Create (or update) the «Spring Boot» Route: groups, topics and two pages each.

Run it against an instance on purpose, with the credentials in the environment:

    SUPABASE_URL=... SUPABASE_SERVICE_KEY=... .venv/bin/python scripts/seed_routes.py

It is idempotent: nodes are found by their `route_key` and updated in place. Only topic 1 has real
(sample) content; every other page says it is not written yet. The topic list is the one place
to change when the course changes: the order here is the order of the Route.
"""

from __future__ import annotations

import os
import sys

from supabase import create_client

# (group, [topic titles]) in the order of the Route. The groups are the ten topics of the virtual
# classroom, plus a final one for mock exams.
COURSE: list[tuple[str, list[str]]] = [
    ("Tema 1 · Introducción", ["¿Por qué existe Spring Boot?", "Qué hace una aplicación web"]),
    ("Tema 2 · Instalación y primer proyecto", ["El proyecto: Maven y su estructura", "Inyección de dependencias y beans"]),
    ("Tema 3 · Controladores y vistas", ["La ruta y el controlador", "Thymeleaf y el Model", "Datos en la dirección"]),
    ("Tema 4 · Servicios", ["El servicio", "Los scopes de un bean"]),
    ("Tema 5 · Formularios", ["Formularios y DTO", "Validación", "Ficheros y correo"]),
    ("Tema 6 · Modelo y repositorios", ["El modelo: records y Lombok", "El repositorio en memoria", "Streams de Java"]),
    ("Tema 7 · Acceso a datos", ["JPA y las bases de datos", "Relaciones entre entidades", "Consultas y paginación"]),
    ("Tema 8 · Seguridad y control de acceso", ["Spring Security: usuarios y roles", "Permisos por ruta"]),
    ("Tema 9 · API Rest", ["Controlador REST y códigos de estado", "DTO, POST y errores"]),
    ("Tema 10 · Producción y testing", ["Testing", "Del proyecto a producción"]),
    ("Simulacros", ["Examen de prueba, en papel"]),
]

# One line under each topic in the index.
TOPIC_DESCRIPTIONS: dict[str, str] = {
    "¿Por qué existe Spring Boot?": "Qué es Java, qué necesita una web y qué resuelve Spring Boot.",
    "Qué hace una aplicación web": "El navegador pide una página y la aplicación responde.",
    "El proyecto: Maven y su estructura": "Dónde va cada cosa y quién trae las librerías.",
    "Inyección de dependencias y beans": "Quién crea los objetos y cómo te llegan.",
    "La ruta y el controlador": "Quién atiende cada dirección.",
    "Thymeleaf y el Model": "Pasar datos a una página.",
    "Datos en la dirección": "Leer lo que viene en la URL.",
    "El servicio": "Dónde vive la lógica.",
    "Los scopes de un bean": "Cuántos objetos hay y cuánto duran.",
    "Formularios y DTO": "Recibir lo que escribe una persona.",
    "Validación": "Comprobar los datos antes de usarlos.",
    "Ficheros y correo": "Subir archivos y enviar mensajes.",
    "El modelo: records y Lombok": "Las clases de tus datos, con menos código.",
    "El repositorio en memoria": "Guardar y buscar sin base de datos.",
    "Streams de Java": "Filtrar, transformar y ordenar listas.",
    "JPA y las bases de datos": "De objetos Java a tablas.",
    "Relaciones entre entidades": "Uno a muchos y muchos a muchos.",
    "Consultas y paginación": "Pedir justo los datos que hacen falta.",
    "Spring Security: usuarios y roles": "Quién entra y como qué.",
    "Permisos por ruta": "Qué puede ver cada rol.",
    "Controlador REST y códigos de estado": "Responder datos en vez de páginas.",
    "DTO, POST y errores": "Recibir datos y decir qué ha fallado.",
    "Testing": "Comprobar que la aplicación hace lo que dice.",
    "Del proyecto a producción": "Empaquetar y desplegar.",
    "Examen de prueba, en papel": "Un simulacro como el examen.",
}

ROUTE_KEY = "spring-boot"
NOT_WRITTEN = "Esta página aún no está escrita."

# Plain-text copy of the sample pages (topic 1), for the assistant and the search.
T1_THEORY = """# ¿Por qué existe Spring Boot?

Antes de usarlo conviene saber qué problema resuelve.

## Java y las aplicaciones web

Java es un lenguaje para escribir programas. Una web también es un programa: se queda esperando a que un navegador le pida una página, y se la devuelve.

## Lo que cualquier web necesita

Escuchar las peticiones. Leer qué página piden. Elegir qué código responde. Preparar la página. Guardar y leer datos. Dejarlo todo configurado. Sin ayuda, cada proyecto tendría que escribir todo esto desde cero.

## Spring: piezas ya hechas

Spring es un conjunto de piezas ya hechas para esas tareas. En vez de escribirlas tú, las usas. Tu parte es lo que hace tu aplicación.

## Spring Boot: listo para arrancar

Spring Boot coge Spring y lo deja ya configurado, con un servidor incluido. La aplicación arranca con muy poco.

## Comprueba la idea

¿Para qué sirve Spring Boot? Se elige una respuesta y cada opción explica por qué es buena o no.

## Lo que te llevas

Java es el lenguaje con el que escribes la aplicación. Spring trae hechas las tareas que toda web necesita. Spring Boot lo deja configurado y listo para arrancar.
"""

T1_PRACTICE = """# ¿Por qué existe Spring Boot?: práctica

Tres ejercicios sobre lo que acabas de ver. Cada uno abre el siguiente.

## ¿Quién lo hace?

Decide si cada tarea la hace Spring Boot o la escribes tú: arrancar un servidor web, decidir qué se enseña en la dirección /saludo, escuchar las peticiones del navegador, escribir el texto de tu página.

## Relaciona

Une cada palabra con lo que significa: Java, Spring, Spring Boot y aplicación web.

## Ordena

Ordena los pasos del código a una página que se ve en el navegador.
"""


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
        description="El curso de DWCS: de qué es Spring Boot hasta una aplicación entera.",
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
            for kind, letter, position, sample in (
                ("theory", "t", 1, T1_THEORY),
                ("practice", "p", 2, T1_PRACTICE),
            ):
                label = "teoría" if kind == "theory" else "práctica"
                upsert(
                    f"{ROUTE_KEY}/{letter}{n}", topic_id, "page", kind, f"{topic}: {label}", position,
                    content_md=sample if n == 1 else NOT_WRITTEN,
                )
    print(f"Route «Spring Boot» ready: id {route_id}, {n} topics, {n * 2} pages.")


if __name__ == "__main__":
    main()
