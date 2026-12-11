package tn.esprit.events.logistics;
import java.util.*;
import java.math.BigDecimal;
import org.springframework.data.jpa.repository.*;
import org.springframework.data.repository.query.Param;
import org.springframework.data.domain.*;
public interface ReservationRepository extends JpaRepository<Reservation,UUID> {
 @Query("select coalesce(sum(r.quantity),0) from Reservation r where r.resourceId=:id and r.cancelled=false")
 long reserved(@Param("id") UUID id);
 boolean existsByEventIdAndResourceIdAndCancelledFalse(UUID eventId,UUID resourceId);
 Page<Reservation> findByEventId(UUID eventId,Pageable pageable);
 @Query("select coalesce(sum(r.unitPrice*r.quantity),0) from Reservation r where r.cancelled=false")
 BigDecimal reservedCost();
}
