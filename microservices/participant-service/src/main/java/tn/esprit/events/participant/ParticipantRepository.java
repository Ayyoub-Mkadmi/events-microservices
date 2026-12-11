package tn.esprit.events.participant;

import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
public interface ParticipantRepository extends JpaRepository<Participant, UUID> {
 Page<Participant> findByNomContainingIgnoreCaseOrPrenomContainingIgnoreCase(
     String nom, String prenom, Pageable pageable);
}
