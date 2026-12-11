package tn.esprit.events.event;
import jakarta.persistence.*;
import java.time.LocalDate;
import java.util.UUID;
@Entity @Table(name="managed_events")
public class ManagedEvent {
 @Id UUID id;
 @Column(nullable=false,length=200) String title;
 @Column(nullable=false) LocalDate startsOn;
 @Column(nullable=false) LocalDate endsOn;
 int capacity;
 boolean cancelled;
 @Version long version;
 protected ManagedEvent() { }
 ManagedEvent(EventController.EventRequest request) {
  id=UUID.randomUUID();update(request);
 }
 void update(EventController.EventRequest request) {
  title=request.title().strip();startsOn=request.startsOn();endsOn=request.endsOn();capacity=request.capacity();
 }
}
