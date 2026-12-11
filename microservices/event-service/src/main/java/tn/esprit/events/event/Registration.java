package tn.esprit.events.event;
import jakarta.persistence.*;
import java.time.Instant;
import java.util.UUID;
@Entity @Table(name="event_registrations",uniqueConstraints=@UniqueConstraint(columnNames={"event_id","participant_id"}))
public class Registration {
 @Id UUID id;
 @Column(name="event_id",nullable=false) UUID eventId;
 @Column(name="participant_id",nullable=false) UUID participantId;
 @Column(nullable=false) Instant registeredAt;
 protected Registration() { }
 Registration(UUID eventId,UUID participantId) {
  id=UUID.randomUUID();this.eventId=eventId;this.participantId=participantId;registeredAt=Instant.now();
 }
}
