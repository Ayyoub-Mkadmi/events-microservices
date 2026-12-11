package tn.esprit.events.role;

import java.util.concurrent.*;
import org.springframework.http.*;
import org.springframework.web.bind.annotation.*;
import org.axonframework.modelling.command.AggregateNotFoundException;
import org.axonframework.modelling.command.AggregateStreamCreationException;
import org.axonframework.commandhandling.CommandExecutionException;
import tn.esprit.events.role.RoleMessages.CommandFailure;
import io.github.resilience4j.ratelimiter.RequestNotPermitted;
import io.github.resilience4j.circuitbreaker.CallNotPermittedException;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

@RestControllerAdvice
public class ApiExceptionHandler {
 private static final Logger log=LoggerFactory.getLogger(ApiExceptionHandler.class);
 @ExceptionHandler(CommandExecutionException.class)
 ResponseEntity<ProblemDetail> commandFailure(CommandExecutionException error) {
  Object details=error.getDetails().orElse(null);
  if (details instanceof CommandFailure failure) {
   if ("ROLE_NOT_FOUND".equals(failure.code())) return problem(404,"Profil de rôle absent");
   if ("ROLE_EXISTS".equals(failure.code())) return problem(409,"Profil de rôle déjà enregistré");
  }
  return problem(503,"Résultat de commande non confirmé ; relire la projection avant de réessayer");
 }
 @ExceptionHandler(CommandOutcomeUnknownException.class)
 ResponseEntity<ProblemDetail> uncertain(CommandOutcomeUnknownException e) {
  return problem(504,"Résultat de commande non confirmé ; relire la projection avant de réessayer");
 }
 @ExceptionHandler(ParticipantNotFoundException.class)
 ResponseEntity<ProblemDetail> missing(ParticipantNotFoundException e) { return problem(404,"Participant absent"); }
 @ExceptionHandler(AggregateNotFoundException.class)
 ResponseEntity<ProblemDetail> missingRole(AggregateNotFoundException e) { return problem(404,"Profil de rôle absent"); }
 @ExceptionHandler(AggregateStreamCreationException.class)
 ResponseEntity<ProblemDetail> duplicate(AggregateStreamCreationException e) { return problem(409,"Profil de rôle déjà enregistré"); }
 @ExceptionHandler(RequestNotPermitted.class)
 ResponseEntity<ProblemDetail> rate(RequestNotPermitted e) {
  return ResponseEntity.status(429).header("Retry-After","1")
      .body(ProblemDetail.forStatusAndDetail(HttpStatus.TOO_MANY_REQUESTS,"Limite de 5 requêtes par seconde"));
 }
 @ExceptionHandler({ParticipantUnavailableException.class,CallNotPermittedException.class,TimeoutException.class})
 ResponseEntity<ProblemDetail> unavailable(Exception e) {
  return ResponseEntity.status(503).header("Retry-After","10")
      .body(ProblemDetail.forStatusAndDetail(HttpStatus.SERVICE_UNAVAILABLE,"Dépendance indisponible ; aucune écriture effectuée"));
 }
 @ExceptionHandler(ExecutionException.class)
 ResponseEntity<ProblemDetail> queryFailure(ExecutionException e) {
  log.warn("Query failed: {}",e.getClass().getSimpleName()); return problem(503,"Lecture temporairement indisponible");
 }
 private ResponseEntity<ProblemDetail> problem(int status,String detail) {
  return ResponseEntity.status(status).body(ProblemDetail.forStatusAndDetail(HttpStatusCode.valueOf(status),detail));
 }
}
