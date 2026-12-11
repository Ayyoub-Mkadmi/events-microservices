package tn.esprit.events.contracts;
import java.time.LocalDate;
import java.util.UUID;
public record EventView(UUID id,String title,LocalDate startsOn,LocalDate endsOn,int capacity,boolean cancelled,long registrations) { }
