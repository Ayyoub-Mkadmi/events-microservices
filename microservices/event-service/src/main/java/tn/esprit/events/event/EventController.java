package tn.esprit.events.event;
import java.net.URI;
import java.math.BigDecimal;
import java.time.*;
import java.util.*;
import jakarta.validation.Valid;
import jakarta.validation.constraints.*;
import org.springframework.data.domain.*;
import org.springframework.http.*;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import tn.esprit.events.contracts.*;
import tn.esprit.events.support.BusinessClient;

@RestController @RequestMapping("/events")
public class EventController {
 private final EventRepository events;
 private final RegistrationRepository registrations;
 private final BusinessClient clients;
 public EventController(EventRepository events,RegistrationRepository registrations,BusinessClient clients) {
  this.events=events;this.registrations=registrations;this.clients=clients;
 }
 public record EventRequest(@NotBlank @Size(max=200) String title,@NotNull LocalDate startsOn,
     @NotNull LocalDate endsOn,@Min(1) @Max(100000) int capacity) {
  @AssertTrue(message="La fin doit suivre le début")
  public boolean isChronological() { return startsOn==null||endsOn==null||!endsOn.isBefore(startsOn); }
 }
 public record RegistrationRequest(@NotNull UUID participantId) { }
 public record EventPage(List<EventView> content,int page,int size,long totalElements,int totalPages) { }

 @PostMapping @Transactional
 public ResponseEntity<EventView> create(@Valid @RequestBody EventRequest request) {
  var event=events.save(new ManagedEvent(request));
  return ResponseEntity.created(URI.create("/api/events/"+event.id)).body(view(event));
 }
 @GetMapping @Transactional(readOnly=true)
 public EventPage list(@RequestParam(defaultValue="0") int page,@RequestParam(defaultValue="10") int size) {
  if(page<0||size<1||size>50)throw bad("Pagination invalide");
  var result=events.findAll(PageRequest.of(page,size,Sort.by("startsOn","id")));
  return new EventPage(result.getContent().stream().map(this::view).toList(),page,size,result.getTotalElements(),result.getTotalPages());
 }
 @GetMapping("/{id}") @Transactional(readOnly=true)
 public EventView get(@PathVariable UUID id) { return view(require(id)); }
 @PutMapping("/{id}") @Transactional
 public EventView update(@PathVariable UUID id,@Valid @RequestBody EventRequest request) {
  var event=lock(id);
  if(event.cancelled)throw conflict("Événement annulé");
  if(request.capacity()<registrations.countByEventId(id))throw conflict("Capacité inférieure aux inscriptions");
  event.update(request);return view(event);
 }
 @DeleteMapping("/{id}") @ResponseStatus(HttpStatus.NO_CONTENT) @Transactional
 public void cancel(@PathVariable UUID id) { lock(id).cancelled=true; }

 @PostMapping("/{id}/registrations") @Transactional
 public ResponseEntity<RegistrationView> register(@PathVariable UUID id,@Valid @RequestBody RegistrationRequest request) {
  clients.get("participant-service","/participants/"+request.participantId(),ParticipantView.class);
  var event=lock(id);
  if(event.cancelled)throw conflict("Événement annulé");
  if(registrations.existsByEventIdAndParticipantId(id,request.participantId()))throw conflict("Participant déjà inscrit");
  if(registrations.countByEventId(id)>=event.capacity)throw conflict("Événement complet");
  var row=registrations.save(new Registration(id,request.participantId()));
  return ResponseEntity.created(URI.create("/api/events/"+id+"/registrations/"+request.participantId())).body(registration(row));
 }
 @GetMapping("/{id}/registrations") @Transactional(readOnly=true)
 public List<RegistrationView> registered(@PathVariable UUID id) {
  require(id);return registrations.findByEventIdOrderByRegisteredAtAsc(id).stream().map(this::registration).toList();
 }
 @GetMapping("/{id}/registrations/{participantId}") @Transactional(readOnly=true)
 public RegistrationView registration(@PathVariable UUID id,@PathVariable UUID participantId) {
  return registrations.findByEventIdAndParticipantId(id,participantId).map(this::registration)
      .orElseThrow(()->new ResponseStatusException(HttpStatus.NOT_FOUND,"Inscription absente"));
 }
 @DeleteMapping("/{id}/registrations/{participantId}") @ResponseStatus(HttpStatus.NO_CONTENT) @Transactional
 public void unregister(@PathVariable UUID id,@PathVariable UUID participantId) {
  lock(id);
  registrations.findByEventIdAndParticipantId(id,participantId).ifPresent(registrations::delete);
 }
 @GetMapping("/summary") @Transactional(readOnly=true)
 public PlatformSummary summary() {
  return new PlatformSummary(events.count(),0,registrations.count(),0,BigDecimal.ZERO,0,0);
 }
 private ManagedEvent require(UUID id) { return events.findById(id).orElseThrow(()->new ResponseStatusException(HttpStatus.NOT_FOUND,"Événement absent")); }
 private ManagedEvent lock(UUID id) { return events.lock(id).orElseThrow(()->new ResponseStatusException(HttpStatus.NOT_FOUND,"Événement absent")); }
 private EventView view(ManagedEvent event) {
  return new EventView(event.id,event.title,event.startsOn,event.endsOn,event.capacity,event.cancelled,registrations.countByEventId(event.id));
 }
 private RegistrationView registration(Registration row) { return new RegistrationView(row.eventId,row.participantId,row.registeredAt); }
 private ResponseStatusException bad(String message) { return new ResponseStatusException(HttpStatus.BAD_REQUEST,message); }
 private ResponseStatusException conflict(String message) { return new ResponseStatusException(HttpStatus.CONFLICT,message); }
}
