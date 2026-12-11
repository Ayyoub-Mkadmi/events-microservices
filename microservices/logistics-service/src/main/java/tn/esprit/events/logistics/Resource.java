package tn.esprit.events.logistics;
import jakarta.persistence.*;
import java.math.BigDecimal;
import java.util.UUID;
@Entity @Table(name="logistics_resources")
public class Resource {
 @Id UUID id;
 @Column(nullable=false,length=200) String description;
 @Column(nullable=false,precision=12,scale=2) BigDecimal unitPrice;
 int stock;
 boolean active=true;
 @Version long version;
 protected Resource() { }
 Resource(LogisticsController.ResourceRequest request) { id=UUID.randomUUID();update(request); }
 void update(LogisticsController.ResourceRequest request) {
  description=request.description().strip();unitPrice=request.unitPrice();stock=request.stock();
 }
}
