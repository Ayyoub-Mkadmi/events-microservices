package tn.esprit.events.role;

import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;
import org.axonframework.config.ProcessingGroup;
import org.axonframework.eventhandling.EventHandler;
import org.axonframework.eventhandling.DomainEventMessage;
import org.axonframework.queryhandling.QueryHandler;
import static tn.esprit.events.role.RoleMessages.*;

@Component
@ProcessingGroup("roles")
public class RoleProjection {
 private final RoleProjectionRepository repository;
 public RoleProjection(RoleProjectionRepository repository) { this.repository=repository; }
 @EventHandler @Transactional
 public void on(RoleRegistered event) {
  if (!repository.existsById(event.participantId())) repository.save(new RoleProjectionEntity(event.participantId()));
 }
 @EventHandler @Transactional
 public void on(RoleAssigned event,DomainEventMessage<?> message) {
  RoleProjectionEntity row=repository.findById(event.participantId()).orElseThrow();
  if (message.getSequenceNumber()>row.getRevision()) {
   row.project(event.tache(),message.getSequenceNumber()); repository.save(row);
  }
 }
 @EventHandler @Transactional
 public void on(RoleCleared event,DomainEventMessage<?> message) {
  RoleProjectionEntity row=repository.findById(event.participantId()).orElseThrow();
  if (message.getSequenceNumber()>row.getRevision()) {
   row.project(null,message.getSequenceNumber()); repository.save(row);
  }
 }
 @QueryHandler @Transactional(readOnly=true)
 public RoleView handle(FindRole query) {
  return repository.findById(query.participantId())
    .map(p -> new RoleView(p.getParticipantId(),p.getTache(),p.getRevision())).orElse(null);
 }
}
