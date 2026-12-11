package tn.esprit.events.role;

import jakarta.persistence.*;
import java.util.UUID;
import tn.esprit.events.contracts.Tache;

@Entity
@Table(name="role_projection")
public class RoleProjectionEntity {
 @Id private UUID participantId;
 @Enumerated(EnumType.STRING) private Tache tache;
 private long revision;
 protected RoleProjectionEntity() { }
 public RoleProjectionEntity(UUID id) { participantId=id; revision=0; }
 public UUID getParticipantId() { return participantId; }
 public Tache getTache() { return tache; }
 public long getRevision() { return revision; }
 public void project(Tache role,long sequence) { tache=role; revision=sequence; }
}
