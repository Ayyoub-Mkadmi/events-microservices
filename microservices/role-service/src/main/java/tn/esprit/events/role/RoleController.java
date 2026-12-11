package tn.esprit.events.role;

import java.net.URI;
import java.util.*;
import java.util.concurrent.TimeUnit;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotNull;
import org.springframework.http.*;
import org.springframework.web.bind.annotation.*;
import org.axonframework.commandhandling.gateway.CommandGateway;
import org.axonframework.queryhandling.QueryGateway;
import tn.esprit.events.contracts.Tache;
import static tn.esprit.events.role.RoleMessages.*;

@RestController
public class RoleController {
 private final ParticipantClient participants;
 private final CommandGateway commands;
 private final QueryGateway queries;
 public RoleController(ParticipantClient participants,CommandGateway commands,QueryGateway queries) {
  this.participants=participants; this.commands=commands; this.queries=queries;
 }
 public record Assignment(@NotNull Tache tache) { }
 @PostMapping("/commands/roles/{id}")
 public ResponseEntity<Map<String,Object>> register(@PathVariable UUID id) {
  // Never create an orphan aggregate when the directory is unavailable.
  participants.require(id);
  commands.sendAndWait(new RegisterRole(id),5,TimeUnit.SECONDS);
  return ResponseEntity.accepted().location(URI.create("/api/queries/roles/"+id))
    .body(Map.of("participantId",id,"status","ACCEPTED"));
 }
 @PutMapping("/commands/roles/{id}")
 public ResponseEntity<Void> assign(@PathVariable UUID id,@Valid @RequestBody Assignment request) {
  participants.require(id);
  commands.sendAndWait(new AssignRole(id,request.tache()),5,TimeUnit.SECONDS);
  return ResponseEntity.accepted().location(URI.create("/api/queries/roles/"+id)).build();
 }
 @DeleteMapping("/commands/roles/{id}")
 public ResponseEntity<Void> clear(@PathVariable UUID id) {
  commands.sendAndWait(new ClearRole(id),5,TimeUnit.SECONDS);
  return ResponseEntity.accepted().location(URI.create("/api/queries/roles/"+id)).build();
 }
 @GetMapping("/queries/roles/{id}")
 public ResponseEntity<RoleView> get(@PathVariable UUID id) throws Exception {
  RoleView result=queries.query(new FindRole(id),RoleView.class).get(5,TimeUnit.SECONDS);
  return result==null?ResponseEntity.notFound().build():ResponseEntity.ok(result);
 }
 @GetMapping("/catalogue/roles")
 public Tache[] catalogue() { return Tache.values(); }
}
