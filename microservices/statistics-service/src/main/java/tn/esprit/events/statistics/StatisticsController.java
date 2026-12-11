package tn.esprit.events.statistics;
import java.net.URI;
import java.math.BigDecimal;
import java.time.Instant;
import java.util.*;
import org.springframework.data.domain.*;
import org.springframework.http.*;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import tn.esprit.events.contracts.PlatformSummary;
import tn.esprit.events.support.BusinessClient;

@RestController @RequestMapping("/statistics")
public class StatisticsController {
 private final SnapshotRepository snapshots;
 private final BusinessClient clients;
 public StatisticsController(SnapshotRepository snapshots,BusinessClient clients) { this.snapshots=snapshots;this.clients=clients; }
 public record Dashboard(UUID id,Instant collectedAt,long events,long participants,long registrations,
     long resources,BigDecimal reservedCost,long feedback,double averageRating) { }
 public record SnapshotPage(List<Dashboard> content,int page,int size,long totalElements,int totalPages) { }

 @GetMapping("/live")
 public Dashboard live() { return view(collect(),false); }
 @PostMapping("/snapshots")
 public ResponseEntity<Dashboard> save() {
  // Complete all remote reads before opening the short local persistence transaction.
  var row=snapshots.save(collect());
  return ResponseEntity.created(URI.create("/api/statistics/snapshots/"+row.id)).body(view(row,true));
 }
 @GetMapping("/latest") @Transactional(readOnly=true)
 public Dashboard latest() {
  return snapshots.findFirstByOrderByCollectedAtDesc().map(s->view(s,true))
      .orElseThrow(()->new ResponseStatusException(HttpStatus.NOT_FOUND,"Aucun relevé enregistré"));
 }
 @GetMapping("/snapshots/{id}") @Transactional(readOnly=true)
 public Dashboard get(@PathVariable UUID id) {
  return snapshots.findById(id).map(s->view(s,true))
      .orElseThrow(()->new ResponseStatusException(HttpStatus.NOT_FOUND,"Relevé absent"));
 }
 @GetMapping("/snapshots") @Transactional(readOnly=true)
 public SnapshotPage list(@RequestParam(defaultValue="0") int page,@RequestParam(defaultValue="10") int size) {
  if(page<0||size<1||size>50)throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Pagination invalide");
  var rows=snapshots.findAll(PageRequest.of(page,size,Sort.by(Sort.Direction.DESC,"collectedAt","id")));
  return new SnapshotPage(rows.getContent().stream().map(s->view(s,true)).toList(),page,size,rows.getTotalElements(),rows.getTotalPages());
 }
 private StatisticsSnapshot collect() {
  var event=clients.get("event-service","/events/summary",PlatformSummary.class);
  var people=clients.get("participant-service","/participants/summary",PlatformSummary.class);
  var logistics=clients.get("logistics-service","/logistics/summary",PlatformSummary.class);
  var opinions=clients.get("feedback-service","/feedback/summary",PlatformSummary.class);
  var row=new StatisticsSnapshot();row.id=UUID.randomUUID();row.collectedAt=Instant.now().truncatedTo(java.time.temporal.ChronoUnit.MICROS);
  row.events=event.events();row.registrations=event.registrations();row.participants=people.participants();
  row.resources=logistics.resources();row.reservedCost=logistics.reservedCost();
  row.feedback=opinions.feedback();row.averageRating=opinions.averageRating();return row;
 }
 private Dashboard view(StatisticsSnapshot row,boolean persisted) {
  return new Dashboard(persisted?row.id:null,row.collectedAt,row.events,row.participants,row.registrations,
      row.resources,row.reservedCost,row.feedback,row.averageRating);
 }
}
