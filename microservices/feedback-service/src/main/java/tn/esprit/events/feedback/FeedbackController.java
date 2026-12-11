package tn.esprit.events.feedback;
import java.net.URI;
import java.math.BigDecimal;
import java.time.Instant;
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

@RestController @RequestMapping("/feedback")
public class FeedbackController {
 private final FeedbackRepository feedback;
 private final BusinessClient clients;
 public FeedbackController(FeedbackRepository feedback,BusinessClient clients) { this.feedback=feedback;this.clients=clients; }
 public record FeedbackRequest(@NotNull UUID eventId,@NotNull UUID participantId,@Min(1) @Max(5) int rating,
     @NotBlank @Size(max=2000) String comment) { }
 public record UpdateRequest(@Min(1) @Max(5) int rating,@NotBlank @Size(max=2000) String comment) { }
 public record FeedbackView(UUID id,UUID eventId,UUID participantId,int rating,String comment,Instant createdAt) { }
 public record FeedbackPage(List<FeedbackView> content,int page,int size,long totalElements,int totalPages) { }
 @PostMapping @Transactional
 public ResponseEntity<FeedbackView> create(@Valid @RequestBody FeedbackRequest request) {
  var event=clients.get("event-service","/events/"+request.eventId(),EventView.class);
  if(event.cancelled())throw new ResponseStatusException(HttpStatus.CONFLICT,"Événement annulé");
  clients.get("event-service","/events/"+request.eventId()+"/registrations/"+request.participantId(),RegistrationView.class);
  if(feedback.existsByEventIdAndParticipantId(request.eventId(),request.participantId()))
   throw new ResponseStatusException(HttpStatus.CONFLICT,"Avis déjà publié pour ce participant");
  var row=feedback.save(new Feedback(request));
  return ResponseEntity.created(URI.create("/api/feedback/"+row.id)).body(view(row));
 }
 @GetMapping @Transactional(readOnly=true)
 public FeedbackPage list(@RequestParam(required=false) UUID eventId,@RequestParam(defaultValue="0") int page,
     @RequestParam(defaultValue="10") int size) {
  if(page<0||size<1||size>50)throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Pagination invalide");
  var pageable=PageRequest.of(page,size,Sort.by("createdAt","id"));
  var rows=eventId==null?feedback.findAll(pageable):feedback.findByEventId(eventId,pageable);
  return new FeedbackPage(rows.getContent().stream().map(this::view).toList(),page,size,rows.getTotalElements(),rows.getTotalPages());
 }
 @GetMapping("/{id}") @Transactional(readOnly=true)
 public FeedbackView get(@PathVariable UUID id) { return view(require(id)); }
 @PutMapping("/{id}") @Transactional
 public FeedbackView update(@PathVariable UUID id,@Valid @RequestBody UpdateRequest request) {
  var row=require(id);row.rating=request.rating();row.comment=request.comment().strip();return view(row);
 }
 @DeleteMapping("/{id}") @ResponseStatus(HttpStatus.NO_CONTENT) @Transactional
 public void delete(@PathVariable UUID id) { feedback.delete(require(id)); }
 @GetMapping("/summary") @Transactional(readOnly=true)
 public PlatformSummary summary() {
  Double rating=feedback.averageRating();
  return new PlatformSummary(0,0,0,0,BigDecimal.ZERO,feedback.count(),rating==null?0:rating);
 }
 private Feedback require(UUID id) { return feedback.findById(id).orElseThrow(()->new ResponseStatusException(HttpStatus.NOT_FOUND,"Avis absent")); }
 private FeedbackView view(Feedback row) { return new FeedbackView(row.id,row.eventId,row.participantId,row.rating,row.comment,row.createdAt); }
}
