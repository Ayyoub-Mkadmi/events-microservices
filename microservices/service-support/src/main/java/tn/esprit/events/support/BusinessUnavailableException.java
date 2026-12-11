package tn.esprit.events.support;
public class BusinessUnavailableException extends RuntimeException {
 public BusinessUnavailableException() { super("Dépendance métier temporairement indisponible"); }
}
