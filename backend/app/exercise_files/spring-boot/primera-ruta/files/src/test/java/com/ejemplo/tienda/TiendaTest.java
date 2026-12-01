// Las pruebas del ejercicio. No hay que cambiar nada aquí: se pasan con ./mvnw test
package com.ejemplo.tienda;

import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.context.ApplicationContext;
import org.springframework.test.web.servlet.MockMvc;

@SpringBootTest
@AutoConfigureMockMvc
class TiendaTest {

    @Autowired
    MockMvc web;

    @Autowired
    ApplicationContext contexto;

    @Test
    void laPortadaSigueFuncionando() throws Exception {
        web.perform(get("/")).andExpect(status().isOk()).andExpect(content().string("Tienda en marcha"));
    }

    @Test
    void todo1ElSaludoVieneDeUnBean() throws Exception {
        assertTrue(contexto.containsBean("saludador"), "No hay ningún bean llamado saludador: ¿le falta la marca a la clase?");
        web.perform(get("/saludo")).andExpect(status().isOk()).andExpect(content().string("Hola desde Spring"));
    }

    @Test
    void todo2LaOfertaConSuPrincipio() throws Exception {
        web.perform(get("/tienda/oferta")).andExpect(status().isOk()).andExpect(content().string("Oferta del día"));
        web.perform(get("/oferta")).andExpect(status().isNotFound());
    }

    @Test
    void todo3LaPaginaDeInicio() throws Exception {
        web.perform(get("/inicio")).andExpect(status().isOk()).andExpect(content().string(org.hamcrest.Matchers.containsString("Bienvenida")));
    }
}
