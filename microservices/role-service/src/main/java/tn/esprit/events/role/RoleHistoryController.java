package tn.esprit.events.role;

import java.util.List;
import java.util.UUID;
import org.axonframework.eventsourcing.eventstore.EventStore;
import org.axonframework.eventhandling.DomainEventMessage;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import tn.esprit.events.contracts.Tache;
import static tn.esprit.events.role.RoleMessages.*;

/** Read-only inspection of facts in Axon, independent from the current MySQL projection. */
@RestController
public class RoleHistoryController {
 private final EventStore events;
 public RoleHistoryController(EventStore events) { this.events=events; }
 public record HistoryEvent(long sequence, String type, Tache tache, String timestamp) { }
 public record HistoryPage(List<HistoryEvent> content, boolean hasMore, long nextAfter) { }

 @GetMapping("/queries/roles/{id}/history")
 public HistoryPage history(@PathVariable UUID id,
     @RequestParam(defaultValue="-1") long after, @RequestParam(defaultValue="20") int size) {
  if (after < -1 || after==Long.MAX_VALUE || size<1 || size>50) {
   throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Curseur ou taille invalide");
  }
  try (var stream=events.readEvents(id.toString(),after+1).asStream()) {
   var rows=stream.limit(size+1L).map(this::view).toList();
   var content=rows.subList(0,Math.min(size,rows.size()));
   return new HistoryPage(content,rows.size()>size,
       content.isEmpty()?after:content.get(content.size()-1).sequence());
  } catch (RuntimeException failure) {
   // Never return connector configuration, metadata or internal exception messages.
   throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,"Journal temporairement indisponible");
  }
 }
 private HistoryEvent view(DomainEventMessage<?> message) {
  Object payload=message.getPayload();
  String type;
  Tache role=null;
  if (payload instanceof RoleRegistered) type="RoleRegistered";
  else if (payload instanceof RoleAssigned assigned) { type="RoleAssigned"; role=assigned.tache(); }
  else if (payload instanceof RoleCleared) type="RoleCleared";
  else throw new IllegalStateException("Unsupported role event");
  return new HistoryEvent(message.getSequenceNumber(),type,role,message.getTimestamp().toString());
 }
}
