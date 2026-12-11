package tn.esprit.events.statistics;
import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;
@Entity @Table(name="statistics_snapshots")
public class StatisticsSnapshot {
 @Id UUID id;
 @Column(nullable=false) Instant collectedAt;
 long events;
 long participants;
 long registrations;
 long resources;
 @Column(nullable=false,precision=24,scale=2) BigDecimal reservedCost;
 long feedback;
 double averageRating;
 protected StatisticsSnapshot() { }
}
