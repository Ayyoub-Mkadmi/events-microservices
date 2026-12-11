package tn.esprit.events.logistics;
import java.util.*;
import jakarta.persistence.LockModeType;
import org.springframework.data.jpa.repository.*;
import org.springframework.data.repository.query.Param;
public interface ResourceRepository extends JpaRepository<Resource,UUID> {
 @Lock(LockModeType.PESSIMISTIC_WRITE)
 @Query("select r from Resource r where r.id=:id")
 Optional<Resource> lock(@Param("id") UUID id);
}
