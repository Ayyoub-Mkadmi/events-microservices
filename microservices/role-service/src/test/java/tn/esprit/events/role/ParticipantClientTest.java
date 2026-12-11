package tn.esprit.events.role;

import java.time.Duration;
import java.util.*;
import java.util.concurrent.atomic.AtomicInteger;
import org.junit.jupiter.api.*;
import org.springframework.web.client.RestTemplate;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.http.MediaType;
import io.github.resilience4j.retry.*;
import io.github.resilience4j.circuitbreaker.*;
import io.github.resilience4j.ratelimiter.*;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.*;
import static org.springframework.test.web.client.response.MockRestResponseCreators.*;
import static org.springframework.test.web.client.ExpectedCount.*;
import static org.assertj.core.api.Assertions.*;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class ParticipantClientTest {
 private MockRestServiceServer server;
 private ParticipantClient client;
 private CircuitBreaker breaker;
 private final UUID id=UUID.randomUUID();
 @BeforeEach void setup() {
  RestTemplate template=new RestTemplate();
  server=MockRestServiceServer.bindTo(template).build();
  RetryRegistry retries=RetryRegistry.of(RetryConfig.custom().maxAttempts(3)
    .waitDuration(Duration.ofMillis(500)).retryExceptions(ParticipantUnavailableException.class).build());
  CircuitBreakerRegistry breakers=CircuitBreakerRegistry.of(CircuitBreakerConfig.custom()
    .slidingWindowSize(4).minimumNumberOfCalls(4).failureRateThreshold(50)
    .ignoreExceptions(ParticipantNotFoundException.class).build());
  RateLimiterRegistry limiters=RateLimiterRegistry.of(RateLimiterConfig.custom()
    .limitForPeriod(5).limitRefreshPeriod(Duration.ofSeconds(1)).timeoutDuration(Duration.ZERO).build());
  breaker=breakers.circuitBreaker("participants");
  client=new ParticipantClient(template,"http://directory",retries,breakers,limiters);
 }
 private String response() {
  return "{\"id\":\""+id+"\",\"nom\":\"Ali\",\"prenom\":\"Amal\",\"instanceId\":\"p1\"}";
 }
 @Test void retriesExactlyThreeTimesWithConfiguredPause() {
  List<Long> calls=new ArrayList<>();
  server.expect(times(3),requestTo("http://directory/participants/"+id)).andRespond(request -> {
   calls.add(System.nanoTime()); return withServerError().createResponse(request);
  });
  assertThatThrownBy(() -> client.require(id)).isInstanceOf(ParticipantUnavailableException.class);
  assertThat(calls).hasSize(3);
  assertThat(Duration.ofNanos(calls.get(1)-calls.get(0)).toMillis()).isGreaterThanOrEqualTo(450);
  assertThat(Duration.ofNanos(calls.get(2)-calls.get(1)).toMillis()).isGreaterThanOrEqualTo(450);
  assertThat(breaker.getMetrics().getNumberOfFailedCalls()).isEqualTo(1);
  server.verify();
 }
 @Test void notFoundIsNeitherRetriedNorCountedAsDependencyFailure() {
  server.expect(once(),requestTo("http://directory/participants/"+id)).andRespond(withResourceNotFound());
  assertThatThrownBy(() -> client.require(id)).isInstanceOf(ParticipantNotFoundException.class);
  assertThat(breaker.getMetrics().getNumberOfFailedCalls()).isZero(); server.verify();
 }
 @Test void corruptDataCannotReachCommands() {
  server.expect(times(3),requestTo("http://directory/participants/"+id))
    .andRespond(withSuccess("{\"id\":null}",MediaType.APPLICATION_JSON));
  assertThatThrownBy(() -> client.require(id)).isInstanceOf(ParticipantUnavailableException.class); server.verify();
 }
 @Test void rateLimitCountsRequestsNotRetryAttempts() {
  server.expect(times(5),requestTo("http://directory/participants/"+id))
    .andRespond(withSuccess(response(),MediaType.APPLICATION_JSON));
  for(int i=0;i<5;i++) assertThat(client.require(id).id()).isEqualTo(id);
  assertThatThrownBy(() -> client.require(id)).isInstanceOf(RequestNotPermitted.class); server.verify();
 }
 @Test void openCircuitMakesNoNetworkRequest() {
  breaker.transitionToOpenState();
  assertThatThrownBy(() -> client.require(id)).isInstanceOf(CallNotPermittedException.class); server.verify();
 }
 @Test void networkErrorsAreRetriedAndReported() {
  server.expect(times(3),requestTo("http://directory/participants/"+id))
    .andRespond(withException(new java.net.ConnectException("offline")));
  assertThatThrownBy(() -> client.require(id)).isInstanceOf(ParticipantUnavailableException.class); server.verify();
 }
 @Test void missingDiscoveryInstanceIsHandledAsUnavailable() {
  server.expect(times(3),requestTo("http://directory/participants/"+id))
    .andRespond(request -> { throw new IllegalStateException("No instances available for service-inexistant"); });
  assertThatThrownBy(() -> client.require(id)).isInstanceOf(ParticipantUnavailableException.class);
  server.verify();
 }
}
