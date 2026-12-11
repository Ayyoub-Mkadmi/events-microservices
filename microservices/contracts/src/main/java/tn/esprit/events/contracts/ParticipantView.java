package tn.esprit.events.contracts;

import java.util.UUID;
public record ParticipantView(UUID id, String nom, String prenom, String instanceId) { }
