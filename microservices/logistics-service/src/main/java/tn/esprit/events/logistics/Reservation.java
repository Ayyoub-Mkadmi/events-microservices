package tn.esprit.events.logistics;
import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;
@Entity @Table(name="logistics_reservations")
public class Reservation {
 @Id UUID id;
 @Column(nullable=false) UUID eventId;
 @Column(nullable=false) UUID resourceId;
 @Column(nullable=false,length=200) String description;
 int quantity;
 @Column(nullable=false,precision=12,scale=2) BigDecimal unitPrice;
 boolean cancelled;
 @Column(nullable=false) Instant createdAt;
 @Version long version;
 protected Reservation() { }
 Reservation(UUID eventId,Resource resource,int quantity) {
  id=UUID.randomUUID();this.eventId=eventId;resourceId=resource.id;
  description=resource.description;unitPrice=resource.unitPrice;this.quantity=quantity;createdAt=Instant.now();
 }
 BigDecimal total() { return unitPrice.multiply(BigDecimal.valueOf(quantity)); }
}
