package tn.esprit.events.role;

import java.util.UUID;
import java.time.Duration;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.axonframework.commandhandling.gateway.CommandGateway;
import org.axonframework.queryhandling.QueryGateway;
import static tn.esprit.events.role.RoleMessages.*;
import tn.esprit.events.contracts.Tache;
import static org.assertj.core.api.Assertions.*;
import static org.awaitility.Awaitility.await;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

/** Real Spring/Axon event store and tracking processor; H2 replaces MySQL in this test only. */
@SpringBootTest(properties={
 "spring.cloud.config.enabled=false","eureka.client.enabled=false",
 "axon.axonserver.enabled=false","spring.datasource.url=jdbc:h2:mem:role-integration;DB_CLOSE_DELAY=-1",
 "spring.datasource.username=sa","spring.datasource.password=","spring.jpa.hibernate.ddl-auto=create-drop",
 "axon.serializer.general=jackson","axon.serializer.events=jackson","axon.serializer.messages=jackson",
 "axon.eventhandling.processors.roles.mode=tracking","management.tracing.enabled=false"})
@AutoConfigureMockMvc
class RoleCqrsIntegrationTest {
 @Autowired MockMvc mvc;
 @Autowired CommandGateway commands;
 @Autowired QueryGateway queries;
 @MockitoBean ParticipantClient participants;
 @Test void restCommandFlowsThroughEventStoreAndTrackingProjection() throws Exception {
  UUID id=UUID.randomUUID();
  mvc.perform(post("/commands/roles/"+id)).andExpect(status().isAccepted());
  await().atMost(Duration.ofSeconds(10)).untilAsserted(() ->
    assertThat(queries.query(new FindRole(id),RoleView.class).get()).isNotNull());
  mvc.perform(put("/commands/roles/"+id).contentType("application/json")
    .content("{\"tache\":\"SERVEUR\"}")).andExpect(status().isAccepted());
  await().atMost(Duration.ofSeconds(10)).untilAsserted(() -> {
   RoleView view=queries.query(new FindRole(id),RoleView.class).get();
   assertThat(view.tache()).isEqualTo(Tache.SERVEUR); assertThat(view.revision()).isEqualTo(1);
  });
  commands.sendAndWait(new AssignRole(id,Tache.SERVEUR));
  mvc.perform(delete("/commands/roles/"+id)).andExpect(status().isAccepted());
  await().atMost(Duration.ofSeconds(10)).untilAsserted(() -> {
   RoleView view=queries.query(new FindRole(id),RoleView.class).get();
   assertThat(view.tache()).isNull(); assertThat(view.revision()).isEqualTo(2);
  });
  mvc.perform(get("/queries/roles/"+id+"/history"))
    .andExpect(status().isOk()).andExpect(jsonPath("$.content.length()").value(3))
    .andExpect(jsonPath("$.content[0].type").value("RoleRegistered"))
    .andExpect(jsonPath("$.content[1].tache").value("SERVEUR"))
    .andExpect(jsonPath("$.content[2].type").value("RoleCleared"));
  mvc.perform(get("/queries/roles/"+id+"/history?after=0&size=1"))
    .andExpect(status().isOk()).andExpect(jsonPath("$.content[0].sequence").value(1))
    .andExpect(jsonPath("$.hasMore").value(true)).andExpect(jsonPath("$.nextAfter").value(1));
 }
 @Test void missingAggregateIsReportedAs404() throws Exception {
  mvc.perform(put("/commands/roles/"+UUID.randomUUID()).contentType("application/json")
    .content("{\"tache\":\"INVITE\"}")).andExpect(status().isNotFound());
 }
}
