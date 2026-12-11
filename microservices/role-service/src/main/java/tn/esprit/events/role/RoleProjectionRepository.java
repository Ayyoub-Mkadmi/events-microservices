package tn.esprit.events.role;

import org.springframework.data.jpa.repository.JpaRepository;
import java.util.UUID;
public interface RoleProjectionRepository extends JpaRepository<RoleProjectionEntity,UUID> { }
