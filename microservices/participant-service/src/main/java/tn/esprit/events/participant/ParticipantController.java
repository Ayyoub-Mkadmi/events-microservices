package tn.esprit.events.participant;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import java.net.URI;
import java.util.Map;
import java.util.UUID;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.HttpStatus;
import tn.esprit.events.contracts.ParticipantView;

@RestController
@RequestMapping("/participants")
public class ParticipantController {
 private final ParticipantRepository repository;
 private final String instanceId;
 private final boolean faultsEnabled;
 public ParticipantController(ParticipantRepository repository,
    @Value("${INSTANCE_ID:${server.port:18081}}") String instanceId,
    @Value("${demo.faults.enabled:false}") boolean faultsEnabled) {
  this.repository=repository; this.instanceId=instanceId; this.faultsEnabled=faultsEnabled;
 }
 public record CreateParticipant(@NotBlank @Size(max=100) String nom,
                                 @NotBlank @Size(max=100) String prenom) { }
 @PostMapping
 public ResponseEntity<ParticipantView> create(@Valid @RequestBody CreateParticipant request) {
  Participant p=repository.save(new Participant(UUID.randomUUID(),request.nom().trim(),request.prenom().trim()));
  return ResponseEntity.created(URI.create("/participants/"+p.getId())).body(view(p));
 }
 @GetMapping("/{id}")
 public ParticipantView get(@PathVariable UUID id,
    @RequestHeader(value="X-Demo-Fault",defaultValue="none") String fault) throws InterruptedException {
  if (faultsEnabled) {
   switch (fault) {
    case "unavailable" -> throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,"Demonstration fault");
    case "slow" -> Thread.sleep(6000);
    case "corrupt" -> { return new ParticipantView(null,"","",instanceId); }
    case "none" -> { }
    default -> throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Unknown demonstration fault");
   }
  }
  return view(repository.findById(id).orElseThrow(
      () -> new ResponseStatusException(HttpStatus.NOT_FOUND,"Participant absent")));
 }
 @GetMapping("/instance")
 public Map<String,String> instance() { return Map.of("instanceId",instanceId); }
 private ParticipantView view(Participant p) {
  return new ParticipantView(p.getId(),p.getNom(),p.getPrenom(),instanceId);
 }
}
