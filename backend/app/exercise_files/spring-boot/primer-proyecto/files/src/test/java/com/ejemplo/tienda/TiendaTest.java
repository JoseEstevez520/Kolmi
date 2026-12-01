// Las pruebas del ejercicio. No hay que cambiar nada aquí: se pasan con ./mvnw test
package com.ejemplo.tienda;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.test.web.servlet.MockMvc;

@SpringBootTest
@AutoConfigureMockMvc
class TiendaTest {

    @Autowired
    MockMvc web;

    @Value("${server.port:8080}")
    int puerto;

    @Test
    void laPortadaSigueFuncionando() throws Exception {
        web.perform(get("/")).andExpect(status().isOk()).andExpect(content().string("Tienda en marcha"));
    }

    @Test
    void todo1ElSaludo() throws Exception {
        web.perform(get("/saludo")).andExpect(status().isOk()).andExpect(content().string("Hola desde Spring"));
    }

    @Test
    void todo2ElPuerto() {
        assertEquals(9090, puerto, "La aplicación no está configurada para esperar en el 9090");
    }

    @Test
    void todo3LaOferta() throws Exception {
        web.perform(get("/oferta")).andExpect(status().isOk()).andExpect(content().string("Teclado: 75"));
    }
}
