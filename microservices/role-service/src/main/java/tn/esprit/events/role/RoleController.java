package tn.esprit.events.role;

import java.net.URI;
import java.util.*;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.TimeoutException;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotNull;
import org.springframework.http.*;
import org.springframework.web.bind.annotation.*;
import org.springframework.beans.factory.annotation.Value;
import org.axonframework.commandhandling.gateway.CommandGateway;
import org.axonframework.queryhandling.QueryGateway;
import tn.esprit.events.contracts.Tache;
import static tn.esprit.events.role.RoleMessages.*;

@RestController
public class RoleController {
 private final String queryPath;
 private final ParticipantClient participants;
 private final CommandGateway commands;
 private final QueryGateway queries;
 public RoleController(ParticipantClient participants,CommandGateway commands,QueryGateway queries,
     @Value("${demo.role-query-path:/api/queries/roles/}") String queryPath) {
  this.participants=participants; this.commands=commands; this.queries=queries; this.queryPath=queryPath;
 }
 public record Assignment(@NotNull Tache tache) { }
 @PostMapping("/commands/roles/{id}")
 public ResponseEntity<Map<String,Object>> register(@PathVariable UUID id) {
  // Never create an orphan aggregate when the directory is unavailable.
  participants.require(id);
  dispatch(new RegisterRole(id));
  return ResponseEntity.accepted().location(URI.create(queryPath+id))
    .body(Map.of("participantId",id,"status","ACCEPTED"));
 }
 @PutMapping("/commands/roles/{id}")
 public ResponseEntity<Void> assign(@PathVariable UUID id,@Valid @RequestBody Assignment request) {
  participants.require(id);
  dispatch(new AssignRole(id,request.tache()));
  return ResponseEntity.accepted().location(URI.create(queryPath+id)).build();
 }
 @DeleteMapping("/commands/roles/{id}")
 public ResponseEntity<Void> clear(@PathVariable UUID id) {
  dispatch(new ClearRole(id));
  return ResponseEntity.accepted().location(URI.create(queryPath+id)).build();
 }
 @GetMapping("/queries/roles/{id}")
 public ResponseEntity<RoleView> get(@PathVariable UUID id) throws InterruptedException,ExecutionException,TimeoutException {
  RoleView result=queries.query(new FindRole(id),RoleView.class).get(5,TimeUnit.SECONDS);
  return result==null?ResponseEntity.notFound().build():ResponseEntity.ok(result);
 }
 @GetMapping("/catalogue/roles")
 public Tache[] catalogue() { return Tache.values(); }
 private void dispatch(Object command) {
  try {
   commands.send(command).get(5,TimeUnit.SECONDS);
  } catch (InterruptedException e) {
   Thread.currentThread().interrupt(); throw new CommandOutcomeUnknownException();
  } catch (TimeoutException e) {
   throw new CommandOutcomeUnknownException();
  } catch (ExecutionException e) {
   if (e.getCause() instanceof RuntimeException runtime) throw runtime;
   throw new CommandOutcomeUnknownException();
  }
 }
}
