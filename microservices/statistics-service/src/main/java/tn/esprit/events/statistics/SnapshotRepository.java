package tn.esprit.events.statistics;
import java.util.*;
import org.springframework.data.jpa.repository.JpaRepository;
public interface SnapshotRepository extends JpaRepository<StatisticsSnapshot,UUID> {
 Optional<StatisticsSnapshot> findFirstByOrderByCollectedAtDesc();
}
