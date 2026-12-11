package tn.esprit.events.role;

public class ParticipantUnavailableException extends RuntimeException {
 public ParticipantUnavailableException(String reason) { super(reason); }
 public ParticipantUnavailableException(String reason, Throwable cause) { super(reason,cause); }
}
