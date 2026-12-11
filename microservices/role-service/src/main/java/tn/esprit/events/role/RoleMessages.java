package tn.esprit.events.role;

import java.util.UUID;
import org.axonframework.modelling.command.TargetAggregateIdentifier;
import tn.esprit.events.contracts.Tache;

/** Wire contracts have stable names; events describe facts, commands express intent. */
public final class RoleMessages {
 private RoleMessages() { }
 public record RegisterRole(@TargetAggregateIdentifier UUID participantId) { }
 public record AssignRole(@TargetAggregateIdentifier UUID participantId, Tache tache) { }
 public record ClearRole(@TargetAggregateIdentifier UUID participantId) { }
 public record RoleRegistered(UUID participantId) { }
 public record RoleAssigned(UUID participantId,Tache tache) { }
 public record RoleCleared(UUID participantId) { }
 public record FindRole(UUID participantId) { }
 public record RoleView(UUID participantId,Tache tache,long revision) { }
 public record CommandFailure(String code) { }
}
