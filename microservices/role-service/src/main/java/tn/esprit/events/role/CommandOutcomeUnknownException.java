package tn.esprit.events.role;

/** A timed-out command may still commit; clients must read before retrying. */
public class CommandOutcomeUnknownException extends RuntimeException {
 public CommandOutcomeUnknownException() { super("Command result not confirmed"); }
}
