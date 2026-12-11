package tn.esprit.events.gateway;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.reactive.WebFluxTest;
import org.springframework.context.annotation.Import;
import org.springframework.test.web.reactive.server.WebTestClient;
import org.springframework.web.bind.annotation.*;

@WebFluxTest(controllers=GatewaySecurityTest.Probe.class,properties={
 "spring.config.import=","spring.cloud.config.enabled=false","eureka.client.enabled=false",
 "demo.security.username=student","demo.security.password=test-only-long-password"})
@Import({SecurityConfiguration.class,GatewaySecurityTest.Probe.class})
class GatewaySecurityTest {
 @Autowired WebTestClient client;
 @RestController static class Probe {
  @GetMapping("/private") String privateEndpoint() { return "ok"; }
  @GetMapping("/actuator/health") String health() { return "UP"; }
 }
 @Test void anonymousAccessIsRejected() { client.get().uri("/private").exchange().expectStatus().isUnauthorized(); }
 @Test void validCredentialsAllowAccess() {
  client.get().uri("/private").headers(h -> h.setBasicAuth("student","test-only-long-password"))
    .exchange().expectStatus().isOk();
 }
 @Test void incorrectCredentialsAreRejected() {
  client.get().uri("/private").headers(h -> h.setBasicAuth("student","wrong"))
    .exchange().expectStatus().isUnauthorized();
 }
 @Test void healthRemainsAvailable() { client.get().uri("/actuator/health").exchange().expectStatus().isOk(); }
}
