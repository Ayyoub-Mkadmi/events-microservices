package tn.esprit.events.participant;

import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;
public interface ParticipantRepository extends JpaRepository<Participant, UUID> { }
