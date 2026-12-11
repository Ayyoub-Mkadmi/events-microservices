package tn.esprit.events.event;
import java.util.*;
import org.springframework.data.jpa.repository.JpaRepository;
public interface RegistrationRepository extends JpaRepository<Registration,UUID> {
 long countByEventId(UUID eventId);
 boolean existsByEventIdAndParticipantId(UUID eventId,UUID participantId);
 Optional<Registration> findByEventIdAndParticipantId(UUID eventId,UUID participantId);
 List<Registration> findByEventIdOrderByRegisteredAtAsc(UUID eventId);
}
