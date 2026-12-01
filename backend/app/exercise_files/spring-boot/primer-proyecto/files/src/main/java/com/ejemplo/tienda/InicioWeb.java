package com.ejemplo.tienda;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class InicioWeb {

    @GetMapping("/")
    String inicio() {
        return "Tienda en marcha";
    }

    // TODO 1: al pedir /saludo se tiene que contestar: Hola desde Spring

    // TODO 3: al pedir /oferta, crea un Producto llamado "Teclado" con precio 25
    // y contesta su nombre y lo que cuestan 3 unidades: Teclado: 75
}
