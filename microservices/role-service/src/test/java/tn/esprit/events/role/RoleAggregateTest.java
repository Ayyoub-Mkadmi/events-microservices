package tn.esprit.events.role;

import java.util.UUID;
import org.junit.jupiter.api.*;
import org.axonframework.test.aggregate.AggregateTestFixture;
import static tn.esprit.events.role.RoleMessages.*;
import tn.esprit.events.contracts.Tache;

class RoleAggregateTest {
 private AggregateTestFixture<RoleAggregate> fixture;
 private final UUID id=UUID.randomUUID();
 @BeforeEach void setup() { fixture=new AggregateTestFixture<>(RoleAggregate.class); }
 @Test void registerEmitsFact() {
  fixture.givenNoPriorActivity().when(new RegisterRole(id)).expectSuccessfulHandlerExecution()
    .expectEvents(new RoleRegistered(id));
 }
 @Test void duplicateProfileIsRejectedBeforeAppendingAnInvalidSequence() {
  fixture.given(new RoleRegistered(id)).when(new RegisterRole(id))
    .expectException(org.axonframework.commandhandling.CommandExecutionException.class).expectNoEvents();
 }
 @Test void assignmentUsesExistingEnum() {
  fixture.given(new RoleRegistered(id)).when(new AssignRole(id,Tache.SERVEUR))
    .expectSuccessfulHandlerExecution().expectEvents(new RoleAssigned(id,Tache.SERVEUR));
 }
 @Test void replacementRehydratesFromEventHistory() {
  fixture.given(new RoleRegistered(id),new RoleAssigned(id,Tache.INVITE))
    .when(new AssignRole(id,Tache.ORGANISATEUR)).expectSuccessfulHandlerExecution()
    .expectEvents(new RoleAssigned(id,Tache.ORGANISATEUR));
 }
 @Test void identicalAssignmentIsIdempotent() {
  fixture.given(new RoleRegistered(id),new RoleAssigned(id,Tache.SERVEUR))
    .when(new AssignRole(id,Tache.SERVEUR)).expectSuccessfulHandlerExecution().expectNoEvents();
 }
 @Test void clearKeepsProfileAndIsIdempotent() {
  fixture.given(new RoleRegistered(id),new RoleAssigned(id,Tache.ANIMATEUR))
    .when(new ClearRole(id)).expectSuccessfulHandlerExecution().expectEvents(new RoleCleared(id));
  fixture.given(new RoleRegistered(id)).when(new ClearRole(id))
    .expectSuccessfulHandlerExecution().expectNoEvents();
 }
 @Test void nullRoleIsRejectedWithoutEvent() {
  fixture.given(new RoleRegistered(id)).when(new AssignRole(id,null))
    .expectException(IllegalArgumentException.class).expectNoEvents();
 }
 @Test void unknownProfileCannotBeAssigned() {
  fixture.givenNoPriorActivity().when(new AssignRole(id,Tache.INVITE))
    .expectException(org.axonframework.modelling.command.AggregateNotFoundException.class).expectNoEvents();
 }
}
