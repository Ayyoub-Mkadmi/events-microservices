package tn.esprit.events.event;
import java.util.*;
import jakarta.persistence.LockModeType;
import org.springframework.data.jpa.repository.*;
import org.springframework.data.repository.query.Param;
public interface EventRepository extends JpaRepository<ManagedEvent,UUID> {
 @Lock(LockModeType.PESSIMISTIC_WRITE)
 @Query("select e from ManagedEvent e where e.id=:id")
 Optional<ManagedEvent> lock(@Param("id") UUID id);
}
