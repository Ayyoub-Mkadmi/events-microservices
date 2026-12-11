package tn.esprit.events.feedback;
import java.util.UUID;
import org.springframework.data.jpa.repository.*;
import org.springframework.data.domain.*;
public interface FeedbackRepository extends JpaRepository<Feedback,UUID> {
 boolean existsByEventIdAndParticipantId(UUID eventId,UUID participantId);
 Page<Feedback> findByEventId(UUID eventId,Pageable pageable);
 @Query("select avg(f.rating) from Feedback f")
 Double averageRating();
}
