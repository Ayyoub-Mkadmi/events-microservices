package tn.esprit.events.support;
import java.util.Map;
import org.springframework.http.*;
import org.springframework.web.bind.annotation.*;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.dao.OptimisticLockingFailureException;
import org.springframework.dao.DataAccessResourceFailureException;
import org.springframework.transaction.CannotCreateTransactionException;
import io.github.resilience4j.circuitbreaker.CallNotPermittedException;

@RestControllerAdvice
public class BusinessErrors {
 @ExceptionHandler({BusinessUnavailableException.class,CallNotPermittedException.class,
     DataAccessResourceFailureException.class,CannotCreateTransactionException.class})
 ResponseEntity<ProblemDetail> unavailable(RuntimeException failure) {
  return ResponseEntity.status(503).header("Retry-After","10").body(
    ProblemDetail.forStatusAndDetail(HttpStatus.SERVICE_UNAVAILABLE,
      "Dépendance indisponible ; opération non confirmée"));
 }
 @ExceptionHandler({DataIntegrityViolationException.class,OptimisticLockingFailureException.class})
 ResponseEntity<ProblemDetail> conflict(RuntimeException failure) {
  return ResponseEntity.status(409).body(ProblemDetail.forStatusAndDetail(HttpStatus.CONFLICT,
      "Modification concurrente ou ressource déjà enregistrée"));
 }
}
