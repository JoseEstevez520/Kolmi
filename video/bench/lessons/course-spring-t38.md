# Desplegables: <select> y onchange

Cargar opciones desde BD con findAll(), th:field en alta y onchange para filtrar.

## De dónde sale la List

El desplegable necesita una List completa con `deptoRepo.findAll()`, sin `Pageable`. Guárdala en el `Model` antes de devolver la vista.

En HTML, `th:each` crea una `<option>` por elemento. `th:value` fija el id que viaja al servidor y `th:text` el nombre que ve la persona.

```
model.addAttribute("listaDepartamentos",
        deptoRepo.findAll());
```

```
<select>
  <option th:each="d : ${listaDepartamentos}"
          th:value="${d.id}"
          th:text="${d.nombre}">Depto</option>
</select>
```

## En formulario: th:field

En `GET /new`, mete dos atributos en el `Model`: `empleadoForm` y `listaDepartamentos`.

Dentro de `<form th:object="${empleadoForm}">`, `<select th:field="*{departamento}">` enlaza el campo. Spring convierte el `id` enviado directo a `Departamento`.

```
@GetMapping("/new")
String nuevo(Model model) {
    model.addAttribute("empleadoForm", new Empleado());
    model.addAttribute("listaDepartamentos", deptoRepo.findAll());
    return "form";
}
```

```
<form th:object="${empleadoForm}" th:action="@{/save}" method="post">
  <select th:field="*{departamento}">
    <option th:each="d : ${listaDepartamentos}"
            th:value="${d.id}"
            th:text="${d.nombre}">Depto</option>
  </select>
</form>
```

## En lista: onchange + th:selected

Para filtrar una lista al cambiar, usa `onchange="changeDepto()"` y `th:selected="${d.id == deptoSeleccionado}"`. Ojo: `<select>` y `onchange` NO salen en la chuleta; `th:each`, `th:text` y `th:field` sí, en la página 1.

`changeDepto()` lee el `value` elegido y redirige con `window.location.href`.

El controlador recibe ese `id` con `@PathVariable Long id` y recarga la lista filtrada y `deptoSeleccionado`.

```
<select id="depto" onchange="changeDepto()">
  <option value="0">Todos</option>
  <option th:each="d : ${listaDepartamentos}"
          th:value="${d.id}" th:text="${d.nombre}"
          th:selected="${d.id == deptoSeleccionado}">Depto</option>
</select>
```

```
<script>
  function changeDepto() {
    const id = document.getElementById("depto").value;
    window.location.href = id === "0" ? "/list" : "/list/depto/" + id;
  }
</script>
```

```
@GetMapping("/list/depto/{id}")
String porDepto(@PathVariable Long id, Model model) {
    model.addAttribute("listaDepartamentos", deptoRepo.findAll());
    model.addAttribute("deptoSeleccionado", id);
    model.addAttribute("empleados", empRepo.findByDepartamentoId(id));
    return "list";
}
```

## Comprueba las piezas

Distingue cada parte del desplegable.

1. Para cargar las opciones de un `<select>` desde BD, ¿qué devuelve el repositorio?

Opciones: Un `Page` usando `Pageable` · Una `List` normal con `findAll()` · Un `Optional` con `findById()`

2. En `<option th:value="${d.id}" th:text="${d.nombre}">`, ¿qué viaja al servidor al elegir «Ventas» (`id` `3`)?

Opciones: Viaja «Ventas» y la persona ve `3` · Viaja el objeto `Departamento` completo · Viaja `3` y la persona ve «Ventas»

3. ¿Qué se usa en cada pantalla?

Opciones: Formulario de alta: `th:field`; lista con filtro: `onchange` + `th:selected` · Formulario de alta: `onchange`; lista con filtro: `th:field` · Ambas usan solo `th:selected`

## Comprueba la ruta

Una sola respuesta es la buena.

Si `changeDepto()` hace `window.location.href = "/list/depto/" + id`, ¿qué recibe el parámetro del controlador?

- `@GetMapping("/list/depto")` con `@RequestParam Long id`
- `@PostMapping("/list/depto/{id}")` con `@RequestBody Long id`
- `@GetMapping("/list/depto/{id}")` con `@PathVariable Long id`
- `@GetMapping("/list/depto/{id}")` con `@ModelAttribute Long id`

## Lo que te llevas

Carga las opciones con `findAll()` (`List`, sin `Pageable`): `th:value` envía el `id` y `th:text` muestra el nombre.

En formularios (`th:object`), `<select th:field="*{departamento}">` enlaza el campo y Spring convierte el `id` a `Departamento`.

En listas, `onchange` navega a `/list/depto/{id}`, `@PathVariable Long id` filtra y `th:selected` mantiene marcada la opción.
