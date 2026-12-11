package tn.esprit.events.role;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.axonframework.eventsourcing.eventstore.*;
import static org.mockito.Mockito.*;
import static org.mockito.ArgumentMatchers.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@WebMvcTest(controllers=RoleHistoryController.class,properties={
 "spring.config.import=","spring.cloud.config.enabled=false","eureka.client.enabled=false","axon.axonserver.enabled=false"})
class RoleHistoryApiTest {
 @Autowired MockMvc mvc;
 @MockitoBean EventStore events;
 @Test void rejectsInvalidCursorAndPageSizeBeforeReadingStore() throws Exception {
  String path="/queries/roles/"+UUID.randomUUID()+"/history";
  mvc.perform(get(path+"?after=-2")).andExpect(status().isBadRequest());
  mvc.perform(get(path+"?size=51")).andExpect(status().isBadRequest());
  verifyNoInteractions(events);
 }
 @Test void emptyStreamIsAnEmptyHistory() throws Exception {
  when(events.readEvents(anyString(),anyLong())).thenReturn(DomainEventStream.empty());
  mvc.perform(get("/queries/roles/"+UUID.randomUUID()+"/history"))
    .andExpect(status().isOk()).andExpect(jsonPath("$.content").isEmpty())
    .andExpect(jsonPath("$.hasMore").value(false));
 }
 @Test void connectorFailureIsSanitized() throws Exception {
  when(events.readEvents(anyString(),anyLong())).thenThrow(new IllegalStateException("private-connector-secret"));
  mvc.perform(get("/queries/roles/"+UUID.randomUUID()+"/history"))
    .andExpect(status().isServiceUnavailable())
    .andExpect(content().string(org.hamcrest.Matchers.not(org.hamcrest.Matchers.containsString("private-connector-secret"))));
 }
}
