package tn.esprit.events.gateway;

import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.HashSet;
import java.util.Set;
import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.autoconfigure.web.reactive.AutoConfigureWebTestClient;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.reactive.server.WebTestClient;
import static org.assertj.core.api.Assertions.assertThat;

/** Actual HTTP routing and LoadBalancer, using two lightweight backend servers. */
@SpringBootTest(webEnvironment=SpringBootTest.WebEnvironment.RANDOM_PORT,properties={
 "spring.cloud.config.enabled=false","eureka.client.enabled=false",
 "demo.security.username=student","demo.security.password=test-only-long-password",
 "spring.cloud.gateway.routes[0].id=participants",
 "spring.cloud.gateway.routes[0].uri=lb://participant-service",
 "spring.cloud.gateway.routes[0].predicates[0]=Path=/api/participants/**",
 "spring.cloud.gateway.routes[0].filters[0]=StripPrefix=1"})
@AutoConfigureWebTestClient
class GatewayLoadBalancingTest {
 private static final HttpServer FIRST=start("participant-test-1");
 private static final HttpServer SECOND=start("participant-test-2");
 @Autowired WebTestClient client;
 private static HttpServer start(String instance) {
  try {
   HttpServer server=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);
   server.createContext("/participants/instance", exchange -> {
    byte[] body=("{\"instanceId\":\""+instance+"\"}").getBytes(StandardCharsets.UTF_8);
    exchange.getResponseHeaders().set("Content-Type","application/json");
    exchange.sendResponseHeaders(200,body.length);
    try(var stream=exchange.getResponseBody()) { stream.write(body); }
   });
   server.start(); return server;
  } catch(java.io.IOException e) { throw new IllegalStateException(e); }
 }
 @DynamicPropertySource static void instances(DynamicPropertyRegistry registry) {
  registry.add("spring.cloud.discovery.client.simple.instances.participant-service[0].uri",
    () -> "http://127.0.0.1:"+FIRST.getAddress().getPort());
  registry.add("spring.cloud.discovery.client.simple.instances.participant-service[1].uri",
    () -> "http://127.0.0.1:"+SECOND.getAddress().getPort());
 }
 @AfterAll static void stop() { FIRST.stop(0); SECOND.stop(0); }
 @Test void authenticatedRouteReachesBothDiscoveredInstances() {
  Set<String> seen=new HashSet<>();
  for(int i=0;i<8;i++) {
   byte[] body=client.get().uri("/api/participants/instance")
     .headers(h -> h.setBasicAuth("student","test-only-long-password"))
     .exchange().expectStatus().isOk().expectBody().returnResult().getResponseBody();
   seen.add(new String(body,StandardCharsets.UTF_8));
  }
  assertThat(seen).hasSize(2);
 }
}
