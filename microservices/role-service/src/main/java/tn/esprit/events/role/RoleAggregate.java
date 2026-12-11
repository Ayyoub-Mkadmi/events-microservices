package tn.esprit.events.role;

import java.util.UUID;
import org.axonframework.spring.stereotype.Aggregate;
import org.axonframework.modelling.command.AggregateIdentifier;
import org.axonframework.commandhandling.CommandHandler;
import org.axonframework.commandhandling.CommandExecutionException;
import org.axonframework.modelling.command.CreationPolicy;
import org.axonframework.modelling.command.AggregateCreationPolicy;
import org.axonframework.eventsourcing.EventSourcingHandler;
import static org.axonframework.modelling.command.AggregateLifecycle.apply;
import static tn.esprit.events.role.RoleMessages.*;
import tn.esprit.events.contracts.Tache;

@Aggregate
public class RoleAggregate {
 @AggregateIdentifier private UUID participantId;
 private Tache role;
 protected RoleAggregate() { }
 @CommandHandler
 @CreationPolicy(AggregateCreationPolicy.CREATE_IF_MISSING)
 public void handle(RegisterRole command) {
  if (command.participantId()==null) throw new IllegalArgumentException("Participant required");
  if (participantId!=null) throw new CommandExecutionException("Role profile exists",null,new CommandFailure("ROLE_EXISTS"));
  apply(new RoleRegistered(command.participantId()));
 }
 @CommandHandler public void handle(AssignRole command) {
  if (command.tache()==null) throw new IllegalArgumentException("Role required");
  if (role!=command.tache()) apply(new RoleAssigned(participantId,command.tache()));
 }
 @CommandHandler public void handle(ClearRole command) {
  if (role!=null) apply(new RoleCleared(participantId));
 }
 @EventSourcingHandler public void on(RoleRegistered event) { participantId=event.participantId(); }
 @EventSourcingHandler public void on(RoleAssigned event) { role=event.tache(); }
 @EventSourcingHandler public void on(RoleCleared event) { role=null; }
}
