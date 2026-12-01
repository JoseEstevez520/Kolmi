package com.ejemplo.tienda;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class InicioWeb {

    @GetMapping("/")
    String inicio() {
        return "Tienda en marcha";
    }

    // TODO 1: al pedir /saludo se contesta lo que entrega el método saludar() de un bean
    // Saludador, que esta clase pide en su constructor. Saludador es una clase nueva.
}
