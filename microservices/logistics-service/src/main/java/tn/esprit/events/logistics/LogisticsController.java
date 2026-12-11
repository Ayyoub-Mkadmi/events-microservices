package tn.esprit.events.logistics;
import java.net.URI;
import java.math.BigDecimal;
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

@RestController @RequestMapping("/logistics")
public class LogisticsController {
 private final ResourceRepository resources;
 private final ReservationRepository reservations;
 private final BusinessClient clients;
 public LogisticsController(ResourceRepository resources,ReservationRepository reservations,BusinessClient clients) {
  this.resources=resources;this.reservations=reservations;this.clients=clients;
 }
 public record ResourceRequest(@NotBlank @Size(max=200) String description,
     @NotNull @DecimalMin("0.00") @Digits(integer=10,fraction=2) BigDecimal unitPrice,
     @Min(0) @Max(1000000) int stock) { }
 public record ReservationRequest(@NotNull UUID eventId,@NotNull UUID resourceId,
     @Min(1) @Max(1000000) int quantity) { }
 public record ResourceView(UUID id,String description,BigDecimal unitPrice,int stock,long available,boolean active) { }
 public record ReservationView(UUID id,UUID eventId,UUID resourceId,String description,int quantity,
     BigDecimal unitPrice,BigDecimal total,boolean cancelled) { }
 public record ResultPage<T>(List<T> content,int page,int size,long totalElements,int totalPages) { }
 @PostMapping("/resources") @Transactional
 public ResponseEntity<ResourceView> create(@Valid @RequestBody ResourceRequest request) {
  var row=resources.save(new Resource(request));
  return ResponseEntity.created(URI.create("/api/logistics/resources/"+row.id)).body(view(row));
 }
 @GetMapping("/resources") @Transactional(readOnly=true)
 public ResultPage<ResourceView> list(@RequestParam(defaultValue="0") int page,@RequestParam(defaultValue="10") int size) {
  var result=resources.findAll(page(page,size,"description","id"));
  return new ResultPage<>(result.getContent().stream().map(this::view).toList(),page,size,result.getTotalElements(),result.getTotalPages());
 }
 @GetMapping("/resources/{id}") @Transactional(readOnly=true)
 public ResourceView get(@PathVariable UUID id) { return view(require(id)); }
 @PutMapping("/resources/{id}") @Transactional
 public ResourceView update(@PathVariable UUID id,@Valid @RequestBody ResourceRequest request) {
  var row=lock(id);
  if(!row.active)throw conflict("Ressource archivée");
  if(request.stock()<reservations.reserved(id))throw conflict("Stock inférieur aux réservations actives");
  row.update(request);return view(row);
 }
 @DeleteMapping("/resources/{id}") @ResponseStatus(HttpStatus.NO_CONTENT) @Transactional
 public void archive(@PathVariable UUID id) {
  var row=lock(id);
  if(reservations.reserved(id)>0)throw conflict("Libérer les réservations avant archivage");
  row.active=false;
 }
 @PostMapping("/reservations") @Transactional
 public ResponseEntity<ReservationView> reserve(@Valid @RequestBody ReservationRequest request) {
  var event=clients.get("event-service","/events/"+request.eventId(),EventView.class);
  if(event.cancelled())throw conflict("Événement annulé");
  var resource=lock(request.resourceId());
  if(!resource.active)throw conflict("Ressource archivée");
  if(reservations.existsByEventIdAndResourceIdAndCancelledFalse(request.eventId(),request.resourceId()))
   throw conflict("Ressource déjà réservée pour cet événement");
  if(request.quantity()>resource.stock-reservations.reserved(resource.id))throw conflict("Stock insuffisant");
  var row=reservations.save(new Reservation(request.eventId(),resource,request.quantity()));
  return ResponseEntity.created(URI.create("/api/logistics/reservations/"+row.id)).body(reservation(row));
 }
 @GetMapping("/reservations") @Transactional(readOnly=true)
 public ResultPage<ReservationView> reserved(@RequestParam(required=false) UUID eventId,
     @RequestParam(defaultValue="0") int page,@RequestParam(defaultValue="10") int size) {
  var pageable=page(page,size,"createdAt","id");
  var result=eventId==null?reservations.findAll(pageable):reservations.findByEventId(eventId,pageable);
  return new ResultPage<>(result.getContent().stream().map(this::reservation).toList(),page,size,result.getTotalElements(),result.getTotalPages());
 }
 @DeleteMapping("/reservations/{id}") @ResponseStatus(HttpStatus.NO_CONTENT) @Transactional
 public void release(@PathVariable UUID id) {
  var row=reservations.findById(id).orElseThrow(()->new ResponseStatusException(HttpStatus.NOT_FOUND,"Réservation absente"));
  lock(row.resourceId);row.cancelled=true;
 }
 @GetMapping("/summary") @Transactional(readOnly=true)
 public PlatformSummary summary() {
  return new PlatformSummary(0,0,0,resources.count(),reservations.reservedCost(),0,0);
 }
 private Resource require(UUID id) { return resources.findById(id).orElseThrow(()->new ResponseStatusException(HttpStatus.NOT_FOUND,"Ressource absente")); }
 private Resource lock(UUID id) { return resources.lock(id).orElseThrow(()->new ResponseStatusException(HttpStatus.NOT_FOUND,"Ressource absente")); }
 private ResourceView view(Resource row) { return new ResourceView(row.id,row.description,row.unitPrice,row.stock,row.stock-reservations.reserved(row.id),row.active); }
 private ReservationView reservation(Reservation row) { return new ReservationView(row.id,row.eventId,row.resourceId,row.description,row.quantity,row.unitPrice,row.total(),row.cancelled); }
 private PageRequest page(int page,int size,String... sort) {
  if(page<0||size<1||size>50)throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Pagination invalide");
  return PageRequest.of(page,size,Sort.by(sort));
 }
 private ResponseStatusException conflict(String text) { return new ResponseStatusException(HttpStatus.CONFLICT,text); }
}
