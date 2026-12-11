package tn.esprit.events.role;

import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.orm.jpa.DataJpaTest;
import org.springframework.context.annotation.Import;
import org.axonframework.eventhandling.GenericDomainEventMessage;
import static tn.esprit.events.role.RoleMessages.*;
import tn.esprit.events.contracts.Tache;
import static org.assertj.core.api.Assertions.*;

@DataJpaTest(properties={"spring.config.import=","spring.cloud.config.enabled=false",
 "eureka.client.enabled=false","axon.axonserver.enabled=false"})
@Import(RoleProjection.class)
class RoleProjectionTest {
 @Autowired RoleProjection projection;
 @Autowired RoleProjectionRepository repository;
 @Autowired jakarta.persistence.EntityManager em;
 @Test void persistsProjectionAndIgnoresDuplicateOrOlderEvents() {
  UUID id=UUID.randomUUID();
  projection.on(new RoleRegistered(id));
  var assigned=new RoleAssigned(id,Tache.SERVEUR);
  projection.on(assigned,new GenericDomainEventMessage<>("RoleAggregate",id.toString(),1,assigned));
  em.flush(); em.clear();
  assertThat(projection.handle(new FindRole(id)).tache()).isEqualTo(Tache.SERVEUR);
  var cleared=new RoleCleared(id);
  projection.on(cleared,new GenericDomainEventMessage<>("RoleAggregate",id.toString(),2,cleared));
  projection.on(assigned,new GenericDomainEventMessage<>("RoleAggregate",id.toString(),1,assigned));
  projection.on(new RoleRegistered(id)); // replay must not reset an existing read model
  em.flush(); em.clear();
  RoleView view=projection.handle(new FindRole(id));
  assertThat(view.tache()).isNull(); assertThat(view.revision()).isEqualTo(2);
  assertThat(repository.count()).isEqualTo(1);
 }
 @Test void missingProjectionReturnsNoInventedRole() {
  assertThat(projection.handle(new FindRole(UUID.randomUUID()))).isNull();
 }
}
