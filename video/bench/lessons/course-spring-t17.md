# Validación

Comprobar los datos antes de usarlos.

## Los datos pueden venir mal

Alguien rellena el formulario de registro. Deja el nombre vacío, o la clave en dos letras, o pide cero unidades.

Si el método los usa tal cual, la aplicación guarda datos que no valen.

El navegador puede avisar si el `<input>` lleva la palabra `required`. Pero esa comprobación se puede saltar: se puede mandar la petición con otro programa, sin tu página.

Por eso el servidor comprueba siempre. Y las reglas se escriben una vez, en el DTO.

```
<input type="text" name="nombre" required>
```

## Las reglas, en el DTO

Una regla es una marca con `@` sobre un componente del DTO. Como las marcas que ya conoces, Spring las lee.

`@NotBlank`: el texto no puede estar vacío ni ser solo espacios.

`@Size(min = 3, max = 10)`: si llega texto, debe tener de 3 a 10 caracteres. Si el campo no se envía, `@Size` por sí sola lo acepta; para exigirlo, combínala con `@NotBlank`.

`@Min(1)`: el número vale 1 o más.

Cada una puede llevar un `message`: el texto que verá quien se equivoque.

Las marcas vienen en una librería. Se añade con el starter `spring-boot-starter-validation` en el `pom.xml`.

```
record RegistroForm(
        @NotBlank(message = "Escribe un nombre")
        String nombre,
        @Size(min = 3, max = 10,
              message = "La clave tiene de 3 a 10 letras")
        String clave,
        @Min(value = 1, message = "Al menos 1 unidad")
        int unidades) {}
```

```
<dependency>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-starter-validation</artifactId>
</dependency>
```

## Vacío y null

Hay tres marcas parecidas para el texto: `@NotNull`, `@NotEmpty` y `@NotBlank`. Se distinguen por lo que dejan pasar.

Un campo de formulario que se deja vacío llega como texto vacío, `""`. No llega como `null`: eso solo pasa si el campo ni siquiera viene en la petición.

Por eso `@NotNull` solo rechaza `null`, y un formulario casi nunca manda `null`. `@NotEmpty` rechaza `null` y `""`, pero deja pasar `"   "`.

`@NotBlank` rechaza los tres. Para un texto obligatorio, `@NotBlank`.

## Comprobar al recibir

Las reglas no se comprueban solas. El método pide que Spring las compruebe: `@Valid` delante del DTO.

Y justo después, un `BindingResult`: ahí Spring deja los errores que encuentra.

El método mira `result.hasErrors()`. Si hay errores, vuelve a enseñar el formulario, para que la persona los corrija.

Si no hay, sigue como en la lección 14: guarda y responde con una redirección.

Un `int` que no es un número también queda como error de ese campo, con un mensaje largo de Spring en inglés. Con un `BindingResult` el método sí se ejecuta (como el record aún no se ha podido construir, ese envío todavía no comprueba las marcas `@`).

Sin el `BindingResult`, un dato que no vale hace que Spring responda `400` y el método ni se ejecuta. Y si no va justo después del DTO, por ejemplo con otro parámetro en medio, también `400`.

```
@PostMapping("/registro")
String enviar(@Valid RegistroForm form,
              BindingResult result) {
    if (result.hasErrors()) {
        return "registro";
    }
    return "redirect:/ok";
}
```

## Enseñar los errores

Al volver al formulario, la persona tiene que ver qué falló.

Junto a cada campo se pone un `<span>`, una etiqueta para un trozo de texto, con un `th:errors`: enseña el `message` de las reglas que no se cumplen en ese campo.

Si no hay error en ese campo, la etiqueta no sale. Y los campos conservan lo que la persona escribió: Spring deja el DTO en el Model con el nombre de su clase en minúscula, `registroForm`.

```
<input type="text" th:field="*{nombre}">
<span th:errors="*{nombre}">Error</span>
```

## Pruébalo

Un `RegistroForm` con `@NotBlank String nombre`, `@Size(min = 3, max = 10) String clave` y `@Min(1) int unidades`. Al enviar se ven los errores de cada campo, o la redirección si no hay ninguno.

## ¿Pasa la regla?

Mira la marca y el valor.

1. El campo se deja vacío. ¿Pasa esta regla?

```
@NotBlank String nombre
```

Opciones: No: un texto vacío no pasa `@NotBlank` · Sí: el campo existe · Sí, porque llega como `null`

2. El campo se deja vacío. ¿Pasa esta regla?

```
@NotNull String nombre
```

Opciones: No: está vacío · Sí: llega como `""`, y eso no es `null` · No compila

3. La clave es `ab`. ¿Pasa esta regla?

```
@Size(min = 3, max = 10) String clave
```

Opciones: Sí: es un texto · Sí: el máximo es 10 · No: tiene 2 letras y el mínimo es 3

## Comprueba la idea

Una sola respuesta es la buena.

El formulario tiene `required` en el campo del nombre. ¿Hace falta `@NotBlank` en el DTO?

- Sí: `required` se puede saltar, y el servidor tiene que comprobar
- No: `required` ya lo comprueba todo
- No: el DTO no admite reglas
- Sí, pero solo si el campo es un número

## Lo que te llevas

Los datos pueden venir mal, y `required` del navegador se puede saltar. El servidor comprueba siempre.

Las reglas son marcas sobre los componentes del DTO: `@NotBlank`, `@Size(min, max)`, `@Min`, cada una con su `message`. Vienen en el starter `spring-boot-starter-validation`.

Un campo vacío llega como `""`: para un texto obligatorio, `@NotBlank`, no `@NotNull`.

`@Valid` delante del DTO y un `BindingResult` justo detrás. Con errores, el formulario otra vez con `th:errors`. Sin `BindingResult`, `400`.
