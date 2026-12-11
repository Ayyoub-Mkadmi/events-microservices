package tn.esprit.events.feedback;
import jakarta.persistence.*;
import java.time.Instant;
import java.util.UUID;
@Entity @Table(name="event_feedback",uniqueConstraints=@UniqueConstraint(columnNames={"event_id","participant_id"}))
public class Feedback {
 @Id UUID id;
 @Column(name="event_id",nullable=false) UUID eventId;
 @Column(name="participant_id",nullable=false) UUID participantId;
 int rating;
 @Column(nullable=false,length=2000) String comment;
 @Column(nullable=false) Instant createdAt;
 @Version long version;
 protected Feedback() { }
 Feedback(FeedbackController.FeedbackRequest request) {
  id=UUID.randomUUID();eventId=request.eventId();participantId=request.participantId();
  rating=request.rating();comment=request.comment().strip();createdAt=Instant.now();
 }
}
