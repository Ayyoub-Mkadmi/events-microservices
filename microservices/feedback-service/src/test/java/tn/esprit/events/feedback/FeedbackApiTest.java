package tn.esprit.events.feedback;
import org.junit.jupiter.api.*;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.*;
import java.time.LocalDate;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;
import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.*;
import static org.mockito.ArgumentMatchers.*;
import tn.esprit.events.support.BusinessClient;
import tn.esprit.events.contracts.*;

@SpringBootTest
@AutoConfigureMockMvc
class FeedbackApiTest {
 @Autowired MockMvc mvc;
 @Autowired ObjectMapper json;
 @MockitoBean BusinessClient clients;
 
 @Autowired FeedbackRepository feedback;
 UUID event=UUID.randomUUID(),person=UUID.randomUUID();
 @BeforeEach void clean() {
  feedback.deleteAll();
  when(clients.get(eq("event-service"),anyString(),eq(EventView.class))).thenReturn(
      new EventView(event,"Forum",LocalDate.now(),LocalDate.now(),10,false,1));
 }
 String request(int rating) {
  return "{\"eventId\":\""+event+"\",\"participantId\":\""+person+"\",\"rating\":"+rating+",\"comment\":\"Très utile\"}";
 }
 @Test void createsUpdatesSummarizesAndDeletes() throws Exception {
  String id=json.readTree(mvc.perform(post("/feedback").contentType("application/json").content(request(4)))
      .andExpect(status().isCreated()).andReturn().getResponse().getContentAsString()).get("id").asText();
  mvc.perform(put("/feedback/"+id).contentType("application/json").content("{\"rating\":5,\"comment\":\"Excellent\"}")).andExpect(status().isOk());
  mvc.perform(get("/feedback/summary")).andExpect(jsonPath("$.feedback").value(1)).andExpect(jsonPath("$.averageRating").value(5.0));
  mvc.perform(get("/feedback?eventId="+event)).andExpect(jsonPath("$.totalElements").value(1));
  mvc.perform(delete("/feedback/"+id)).andExpect(status().isNoContent());
  assertThat(feedback.count()).isZero();
 }
 @Test void duplicatePairIsConflict() throws Exception {
  mvc.perform(post("/feedback").contentType("application/json").content(request(4))).andExpect(status().isCreated());
  mvc.perform(post("/feedback").contentType("application/json").content(request(5))).andExpect(status().isConflict());
  assertThat(feedback.count()).isEqualTo(1);
 }
 @Test void requiresExistingRegistration() throws Exception {
  when(clients.get(eq("event-service"),contains("/registrations/"),eq(RegistrationView.class)))
    .thenThrow(new org.springframework.web.server.ResponseStatusException(org.springframework.http.HttpStatus.NOT_FOUND));
  mvc.perform(post("/feedback").contentType("application/json").content(request(4))).andExpect(status().isNotFound());
  assertThat(feedback.count()).isZero();
 }
 @Test void rejectsOutOfRangeRatingBeforeDependencyAccess() throws Exception {
  mvc.perform(post("/feedback").contentType("application/json").content(request(6))).andExpect(status().isBadRequest());
  verifyNoInteractions(clients);
 }

}
