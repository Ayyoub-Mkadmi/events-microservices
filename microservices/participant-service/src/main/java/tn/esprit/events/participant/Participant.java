package tn.esprit.events.participant;

import jakarta.persistence.*;
import java.util.UUID;

@Entity
@Table(name="participants")
public class Participant {
 @Id private UUID id;
 @Column(nullable=false, length=100) private String nom;
 @Column(nullable=false, length=100) private String prenom;
 protected Participant() { }
 public Participant(UUID id, String nom, String prenom) {
  this.id=id; this.nom=nom; this.prenom=prenom;
 }
 public UUID getId() { return id; }
 public String getNom() { return nom; }
 public String getPrenom() { return prenom; }
}
