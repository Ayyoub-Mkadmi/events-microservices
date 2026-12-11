package tn.esprit.events.role;

import java.util.*;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import io.github.resilience4j.circuitbreaker.CallNotPermittedException;
import io.github.resilience4j.ratelimiter.RequestNotPermitted;
import tn.esprit.events.contracts.ParticipantView;

@RestController
@RequestMapping("/demo")
@ConditionalOnProperty(name="demo.faults.enabled",havingValue="true")
public class DemoController {
 private final ParticipantClient client;
 public DemoController(ParticipantClient client) { this.client=client; }
 public record Result(boolean degraded,ParticipantView participant,String reason) { }
 @GetMapping("/participants/{id}")
 public ResponseEntity<Result> demonstrate(@PathVariable UUID id,
       @RequestParam(defaultValue="none") String fault) {
  if (!Set.of("none","unavailable","slow","corrupt").contains(fault))
   return ResponseEntity.badRequest().body(new Result(true,null,"Unknown fault"));
  try { return ResponseEntity.ok(new Result(false,client.require(id,fault),null)); }
  catch (RequestNotPermitted e) {
   return ResponseEntity.status(429).header("Retry-After","1").body(new Result(true,null,"RATE_LIMITED"));
  } catch (ParticipantUnavailableException | CallNotPermittedException e) {
   return fallback(e);
  }
 }
 // Explicit fallback: no invented participant and never a successful command.
 private ResponseEntity<Result> fallback(RuntimeException cause) {
  String reason=cause instanceof CallNotPermittedException?"CIRCUIT_OPEN":"DEPENDENCY_UNAVAILABLE";
  return ResponseEntity.status(503).body(new Result(true,null,reason));
 }
}
