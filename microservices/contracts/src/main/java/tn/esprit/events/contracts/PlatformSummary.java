package tn.esprit.events.contracts;
import java.math.BigDecimal;
/** Stable cross-service read contract; each producer fills only its owned measures. */
public record PlatformSummary(long events,long participants,long registrations,long resources,
 BigDecimal reservedCost,long feedback,double averageRating) {
 public static PlatformSummary participants(long count) {
  return new PlatformSummary(0,count,0,0,BigDecimal.ZERO,0,0);
 }
}
