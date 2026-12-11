package tn.esprit.events.contracts;
import java.time.Instant;
import java.util.UUID;
public record RegistrationView(UUID eventId,UUID participantId,Instant registeredAt) { }
