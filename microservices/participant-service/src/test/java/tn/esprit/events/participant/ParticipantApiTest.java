package tn.esprit.events.participant;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.web.servlet.MockMvc;
import com.fasterxml.jackson.databind.ObjectMapper;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;
import static org.assertj.core.api.Assertions.assertThat;

@SpringBootTest(properties={
 "spring.config.import=", "spring.cloud.config.enabled=false", "eureka.client.enabled=false",
 "spring.datasource.url=jdbc:h2:mem:participants;DB_CLOSE_DELAY=-1",
 "spring.datasource.username=sa", "spring.datasource.password=", "spring.jpa.hibernate.ddl-auto=create-drop",
 "management.tracing.enabled=false", "demo.faults.enabled=true"
})
@AutoConfigureMockMvc
class ParticipantApiTest {
 @Autowired MockMvc mvc;
 @Autowired ObjectMapper mapper;
 @Autowired ParticipantRepository repository;
 @org.junit.jupiter.api.BeforeEach void clean() { repository.deleteAll(); }
 @Test void searchesNamesAndPagesWithoutLeakingWildcardMatches() throws Exception {
  repository.save(new Participant(java.util.UUID.randomUUID(),"Alpha","Amal"));
  repository.save(new Participant(java.util.UUID.randomUUID(),"Beta","Amal"));
  repository.save(new Participant(java.util.UUID.randomUUID(),"Gamma","Nour"));
  mvc.perform(get("/participants?q=amal&size=1&page=0")).andExpect(status().isOk())
    .andExpect(jsonPath("$.totalElements").value(2)).andExpect(jsonPath("$.content[0].nom").value("Alpha"));
  mvc.perform(get("/participants?q=amal&size=1&page=1")).andExpect(jsonPath("$.content[0].nom").value("Beta"));
  mvc.perform(get("/participants?q=%25")).andExpect(jsonPath("$.totalElements").value(0));
 }
 @Test void rejectsUnboundedDirectoryRequests() throws Exception {
  mvc.perform(get("/participants?size=51")).andExpect(status().isBadRequest());
  mvc.perform(get("/participants?page=-1")).andExpect(status().isBadRequest());
  mvc.perform(get("/participants").param("q","x".repeat(101))).andExpect(status().isBadRequest());
 }
 @Test void summaryCountsOwnedParticipants() throws Exception {
  repository.save(new Participant(java.util.UUID.randomUUID(),"Ben Ali","Amal"));
  mvc.perform(get("/participants/summary")).andExpect(status().isOk())
    .andExpect(jsonPath("$.participants").value(1));
 }
 @Test void createsAndReadsFromDatabase() throws Exception {
  String json=mvc.perform(post("/participants").contentType("application/json")
    .content("{\"nom\":\"Ben Ali\",\"prenom\":\"Amal\"}"))
    .andExpect(status().isCreated()).andExpect(header().exists("Location"))
    .andReturn().getResponse().getContentAsString();
  String id=mapper.readTree(json).get("id").asText();
  assertThat(repository.findById(java.util.UUID.fromString(id))).isPresent();
  mvc.perform(get("/participants/"+id)).andExpect(status().isOk())
    .andExpect(jsonPath("$.nom").value("Ben Ali")).andExpect(jsonPath("$.instanceId").isNotEmpty());
 }
 @Test void rejectsBlankNames() throws Exception {
  mvc.perform(post("/participants").contentType("application/json")
    .content("{\"nom\":\" \",\"prenom\":\"Amal\"}")).andExpect(status().isBadRequest());
 }
 @Test void unknownParticipantIs404AndInvalidUuidIs400() throws Exception {
  mvc.perform(get("/participants/"+java.util.UUID.randomUUID())).andExpect(status().isNotFound());
  mvc.perform(get("/participants/not-a-uuid")).andExpect(status().isBadRequest());
 }
 @Test void faultInjectionIsExplicit() throws Exception {
  mvc.perform(get("/participants/"+java.util.UUID.randomUUID()).header("X-Demo-Fault","unavailable"))
    .andExpect(status().isServiceUnavailable());
 }
}
