package tn.esprit.events.event;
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
class EventApiTest {
 @Autowired MockMvc mvc;
 @Autowired ObjectMapper json;
 @MockitoBean BusinessClient clients;
 
 @Autowired EventRepository events;
 @Autowired RegistrationRepository registrations;
 @BeforeEach void clean() { registrations.deleteAll();events.deleteAll(); }
 String event(int capacity) throws Exception {
  return json.readTree(mvc.perform(post("/events").contentType("application/json").content(
    "{\"title\":\"Forum FST\",\"startsOn\":\"2026-12-11\",\"endsOn\":\"2026-12-12\",\"capacity\":"+capacity+"}"))
    .andExpect(status().isCreated()).andReturn().getResponse().getContentAsString()).get("id").asText();
 }
 @Test void createsListsUpdatesAndCancels() throws Exception {
  String id=event(3);
  mvc.perform(get("/events")).andExpect(jsonPath("$.totalElements").value(1));
  mvc.perform(put("/events/"+id).contentType("application/json").content(
    "{\"title\":\"Forum élargi\",\"startsOn\":\"2026-12-11\",\"endsOn\":\"2026-12-13\",\"capacity\":5}"))
    .andExpect(status().isOk()).andExpect(jsonPath("$.capacity").value(5));
  mvc.perform(delete("/events/"+id)).andExpect(status().isNoContent());
  mvc.perform(get("/events/"+id)).andExpect(jsonPath("$.cancelled").value(true));
  assertThat(events.count()).isEqualTo(1);
 }
 @Test void rejectsDatesAndPaginationWithoutSaving() throws Exception {
  mvc.perform(post("/events").contentType("application/json").content(
    "{\"title\":\"Bad\",\"startsOn\":\"2026-12-12\",\"endsOn\":\"2026-12-11\",\"capacity\":1}")).andExpect(status().isBadRequest());
  mvc.perform(get("/events?size=51")).andExpect(status().isBadRequest());
  mvc.perform(get("/events?page=-1")).andExpect(status().isBadRequest());
  assertThat(events.count()).isZero();
 }
 @Test void registrationCapacityDuplicateAndCancellationRules() throws Exception {
  String id=event(1),person=UUID.randomUUID().toString();
  String request="{\"participantId\":\""+person+"\"}";
  mvc.perform(post("/events/"+id+"/registrations").contentType("application/json").content(request)).andExpect(status().isCreated());
  mvc.perform(post("/events/"+id+"/registrations").contentType("application/json").content(request)).andExpect(status().isConflict());
  mvc.perform(post("/events/"+id+"/registrations").contentType("application/json").content(
    "{\"participantId\":\""+UUID.randomUUID()+"\"}")).andExpect(status().isConflict());
  mvc.perform(get("/events/"+id+"/registrations/"+person)).andExpect(status().isOk());
  mvc.perform(delete("/events/"+id+"/registrations/"+person)).andExpect(status().isNoContent());
  assertThat(registrations.count()).isZero();
  mvc.perform(delete("/events/"+id)).andExpect(status().isNoContent());
  mvc.perform(post("/events/"+id+"/registrations").contentType("application/json").content(request)).andExpect(status().isConflict());
 }
 @Test void concurrentRegistrationsCannotOverbook() throws Exception {
  String id=event(1);
  var pool=java.util.concurrent.Executors.newFixedThreadPool(2);
  try {
   var calls=new ArrayList<java.util.concurrent.Callable<Integer>>();
   for(int i=0;i<2;i++)calls.add(()->mvc.perform(post("/events/"+id+"/registrations").contentType("application/json")
      .content("{\"participantId\":\""+UUID.randomUUID()+"\"}")).andReturn().getResponse().getStatus());
   var results=pool.invokeAll(calls);
   assertThat(List.of(results.get(0).get(),results.get(1).get())).containsExactlyInAnyOrder(201,409);
  }
  finally { pool.shutdownNow(); }
  assertThat(registrations.count()).isEqualTo(1);
 }
 @Test void missingParticipantBlocksRegistration() throws Exception {
  String id=event(2);
  when(clients.get(eq("participant-service"),anyString(),eq(ParticipantView.class)))
    .thenThrow(new tn.esprit.events.support.BusinessUnavailableException());
  mvc.perform(post("/events/"+id+"/registrations").contentType("application/json").content(
      "{\"participantId\":\""+UUID.randomUUID()+"\"}")).andExpect(status().isServiceUnavailable());
  assertThat(registrations.count()).isZero();
 }

}
