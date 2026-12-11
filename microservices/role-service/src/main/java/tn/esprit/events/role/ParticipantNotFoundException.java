package tn.esprit.events.role;

public class ParticipantNotFoundException extends RuntimeException {
 public ParticipantNotFoundException() { super("Participant absent"); }
}
