package tn.esprit.events.role;

import java.net.InetSocketAddress;
import java.time.Duration;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicInteger;
import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.Test;
import org.springframework.boot.web.client.RestTemplateBuilder;
import io.github.resilience4j.retry.RetryConfig;
import io.github.resilience4j.retry.RetryRegistry;
import io.github.resilience4j.circuitbreaker.CircuitBreakerRegistry;
import io.github.resilience4j.ratelimiter.RateLimiterRegistry;
import static org.assertj.core.api.Assertions.*;

class ParticipantTransportTest {
 @Test void realTransportDoesNotMultiplyThreeConfiguredAttemptsOn503() throws Exception {
  AtomicInteger calls=new AtomicInteger();
  HttpServer server=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);
  server.createContext("/participants",exchange -> {
   calls.incrementAndGet(); exchange.sendResponseHeaders(503,-1); exchange.close();
  });
  server.start();
  try {
   var http=new ParticipantHttpConfiguration().participantRestTemplate(new RestTemplateBuilder());
   var retry=RetryRegistry.of(RetryConfig.custom().maxAttempts(3).waitDuration(Duration.ofMillis(1))
     .retryExceptions(ParticipantUnavailableException.class).build());
   var client=new ParticipantClient(http,"http://127.0.0.1:"+server.getAddress().getPort(),retry,
     CircuitBreakerRegistry.ofDefaults(),RateLimiterRegistry.ofDefaults());
   UUID participantId=UUID.randomUUID();
   assertThatThrownBy(() -> client.require(participantId)).isInstanceOf(ParticipantUnavailableException.class);
   assertThat(calls.get()).isEqualTo(3);
  } finally { server.stop(0); }
 }
}
