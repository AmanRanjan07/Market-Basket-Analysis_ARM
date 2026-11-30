package com.smartgrocery.admin;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.security.test.context.support.WithMockUser;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.multipart;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class AdminResearchLabControllerTest {

    @Autowired
    private MockMvc mockMvc;

    @Test
    void unauthenticatedRequestsAreRejected() throws Exception {
        mockMvc.perform(get("/api/admin/research-lab/template"))
                .andExpect(status().isForbidden());
    }

    @Test
    @WithMockUser(username = "customer@basketiq.com", roles = {"USER"})
    void customerRequestsAreForbidden() throws Exception {
        mockMvc.perform(get("/api/admin/research-lab/template"))
                .andExpect(status().isForbidden());
    }

    @Test
    @WithMockUser(username = "admin@basketiq.com", roles = {"ADMIN"})
    void adminRejectsEmptyUploadCleanly() throws Exception {
        MockMultipartFile emptyFile = new MockMultipartFile("file", "empty.csv", "text/csv", new byte[0]);
        mockMvc.perform(multipart("/api/admin/research-lab/inspect-csv")
                        .file(emptyFile))
                .andExpect(status().isBadRequest());
    }
}
