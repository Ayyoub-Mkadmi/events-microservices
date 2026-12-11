package tn.esprit.events.role;

import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.axonframework.commandhandling.gateway.CommandGateway;
import org.axonframework.queryhandling.QueryGateway;
import java.util.concurrent.CompletableFuture;
import static org.mockito.Mockito.*;
import static org.mockito.ArgumentMatchers.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;
import static tn.esprit.events.role.RoleMessages.*;
import tn.esprit.events.contracts.Tache;

@WebMvcTest(controllers=RoleController.class,properties={
 "spring.config.import=","spring.cloud.config.enabled=false","eureka.client.enabled=false",
 "axon.axonserver.enabled=false"})
class RoleApiTest {
 @Autowired MockMvc mvc;
 @MockitoBean ParticipantClient participants;
 @MockitoBean CommandGateway commands;
 @MockitoBean QueryGateway queries;
 @Test void dependencyFailureBlocksCommand() throws Exception {
  UUID id=UUID.randomUUID();
  when(participants.require(id)).thenThrow(new ParticipantUnavailableException("private JDBC details"));
  mvc.perform(post("/commands/roles/"+id)).andExpect(status().isServiceUnavailable())
    .andExpect(content().string(org.hamcrest.Matchers.not(org.hamcrest.Matchers.containsString("private JDBC"))));
  verifyNoInteractions(commands);
 }
 @Test void invalidRoleIs400AndNeverDispatched() throws Exception {
  mvc.perform(put("/commands/roles/"+UUID.randomUUID()).contentType("application/json")
      .content("{\"tache\":\"UNKNOWN\"}")).andExpect(status().isBadRequest());
  verifyNoInteractions(commands,participants);
 }
 @Test void nullRoleIs400() throws Exception {
  mvc.perform(put("/commands/roles/"+UUID.randomUUID()).contentType("application/json")
      .content("{}")).andExpect(status().isBadRequest());
  verifyNoInteractions(commands);
 }
 @Test void queryReadsProjectionThroughQueryGateway() throws Exception {
  UUID id=UUID.randomUUID();
  when(queries.query(new FindRole(id),RoleView.class))
    .thenReturn(CompletableFuture.completedFuture(new RoleView(id,Tache.INVITE,1)));
  mvc.perform(get("/queries/roles/"+id)).andExpect(status().isOk())
    .andExpect(jsonPath("$.tache").value("INVITE")).andExpect(jsonPath("$.revision").value(1));
  verifyNoInteractions(commands,participants);
 }
 @Test void absentProjectionIs404() throws Exception {
  when(queries.query(any(FindRole.class),eq(RoleView.class))).thenReturn(CompletableFuture.completedFuture(null));
  mvc.perform(get("/queries/roles/"+UUID.randomUUID())).andExpect(status().isNotFound());
 }
 @Test void acceptedCommandAdvertisesEventualQueryLocation() throws Exception {
  UUID id=UUID.randomUUID();
  when(commands.send(any())).thenReturn(CompletableFuture.completedFuture(null));
  mvc.perform(put("/commands/roles/"+id).contentType("application/json").content("{\"tache\":\"SERVEUR\"}"))
    .andExpect(status().isAccepted()).andExpect(header().string("Location","/api/queries/roles/"+id));
  verify(commands).send(eq(new AssignRole(id,Tache.SERVEUR)));
 }
 @Test void commandFailureCannotBecomeAnAcceptedResponse() throws Exception {
  when(commands.send(any())).thenReturn(CompletableFuture.failedFuture(
    new org.axonframework.modelling.command.AggregateNotFoundException("missing","Profile absent")));
  mvc.perform(put("/commands/roles/"+UUID.randomUUID()).contentType("application/json")
    .content("{\"tache\":\"SERVEUR\"}")).andExpect(status().isNotFound());
 }
 @Test void serializedBusinessCodeSurvivesRemoteCommandFailure() throws Exception {
  when(commands.send(any())).thenReturn(CompletableFuture.failedFuture(
    new org.axonframework.commandhandling.CommandExecutionException("private server details",null,
      new CommandFailure("ROLE_EXISTS"))));
  mvc.perform(post("/commands/roles/"+UUID.randomUUID())).andExpect(status().isConflict())
    .andExpect(content().string(org.hamcrest.Matchers.not(org.hamcrest.Matchers.containsString("private server"))));
 }
}
