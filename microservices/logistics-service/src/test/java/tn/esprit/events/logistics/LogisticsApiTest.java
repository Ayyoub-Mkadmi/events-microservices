package tn.esprit.events.logistics;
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
class LogisticsApiTest {
 @Autowired MockMvc mvc;
 @Autowired ObjectMapper json;
 @MockitoBean BusinessClient clients;
 
 @Autowired ResourceRepository resources;
 @Autowired ReservationRepository reservations;
 @BeforeEach void clean() {
  reservations.deleteAll();resources.deleteAll();
  when(clients.get(eq("event-service"),anyString(),eq(EventView.class))).thenReturn(
    new EventView(UUID.randomUUID(),"Forum",LocalDate.now(),LocalDate.now(),10,false,0));
 }
 String resource(int stock) throws Exception {
  return json.readTree(mvc.perform(post("/logistics/resources").contentType("application/json").content(
      "{\"description\":\"Chaises\",\"unitPrice\":2.35,\"stock\":"+stock+"}"))
      .andExpect(status().isCreated()).andReturn().getResponse().getContentAsString()).get("id").asText();
 }
 String reserve(String resource,int quantity) {
  return "{\"eventId\":\""+UUID.randomUUID()+"\",\"resourceId\":\""+resource+"\",\"quantity\":"+quantity+"}";
 }
 @Test void exactCostAndHistoricalPriceSurviveCatalogChange() throws Exception {
  String id=resource(10);
  String reservation=json.readTree(mvc.perform(post("/logistics/reservations").contentType("application/json").content(reserve(id,3)))
    .andExpect(status().isCreated()).andExpect(jsonPath("$.total").value(7.05)).andReturn().getResponse().getContentAsString()).get("id").asText();
  mvc.perform(put("/logistics/resources/"+id).contentType("application/json").content(
      "{\"description\":\"Chaises\",\"unitPrice\":9.99,\"stock\":10}")).andExpect(status().isOk());
  mvc.perform(get("/logistics/reservations")).andExpect(jsonPath("$.content[0].unitPrice").value(2.35));
  mvc.perform(get("/logistics/summary")).andExpect(jsonPath("$.reservedCost").value(7.05));
  mvc.perform(delete("/logistics/reservations/"+reservation)).andExpect(status().isNoContent());
  mvc.perform(get("/logistics/resources/"+id)).andExpect(jsonPath("$.available").value(10));
 }
 @Test void refusesOversellingAndStockReduction() throws Exception {
  String id=resource(2);
  mvc.perform(post("/logistics/reservations").contentType("application/json").content(reserve(id,3))).andExpect(status().isConflict());
  mvc.perform(post("/logistics/reservations").contentType("application/json").content(reserve(id,2))).andExpect(status().isCreated());
  mvc.perform(put("/logistics/resources/"+id).contentType("application/json").content(
    "{\"description\":\"Chaises\",\"unitPrice\":2.35,\"stock\":1}")).andExpect(status().isConflict());
  mvc.perform(delete("/logistics/resources/"+id)).andExpect(status().isConflict());
 }
 @Test void concurrentReservationsCannotOversell() throws Exception {
  String id=resource(1);
  var pool=java.util.concurrent.Executors.newFixedThreadPool(2);
  try {
   var calls=new ArrayList<java.util.concurrent.Callable<Integer>>();
   for(int i=0;i<2;i++)calls.add(()->mvc.perform(post("/logistics/reservations").contentType("application/json")
       .content(reserve(id,1))).andReturn().getResponse().getStatus());
   var results=pool.invokeAll(calls);
   assertThat(List.of(results.get(0).get(),results.get(1).get())).containsExactlyInAnyOrder(201,409);
  }
  finally { pool.shutdownNow(); }
  assertThat(reservations.count()).isEqualTo(1);
 }
 @Test void rejectsInvalidMoneyAndArchivedResource() throws Exception {
  mvc.perform(post("/logistics/resources").contentType("application/json").content(
      "{\"description\":\"Invalid\",\"unitPrice\":-0.01,\"stock\":1}")).andExpect(status().isBadRequest());
  String id=resource(2);
  mvc.perform(delete("/logistics/resources/"+id)).andExpect(status().isNoContent());
  mvc.perform(post("/logistics/reservations").contentType("application/json").content(reserve(id,1))).andExpect(status().isConflict());
 }
 @Test void unavailableEventDoesNotReserve() throws Exception {
  String id=resource(2);
  when(clients.get(eq("event-service"),anyString(),eq(EventView.class))).thenThrow(new tn.esprit.events.support.BusinessUnavailableException());
  mvc.perform(post("/logistics/reservations").contentType("application/json").content(reserve(id,1))).andExpect(status().isServiceUnavailable());
  assertThat(reservations.count()).isZero();
 }

}
