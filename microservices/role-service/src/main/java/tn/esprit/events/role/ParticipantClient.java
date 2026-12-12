package tn.esprit.events.role;

import java.util.UUID;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.web.client.RestTemplateBuilder;
import org.springframework.cloud.client.loadbalancer.LoadBalanced;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.*;
import org.springframework.stereotype.Component;
import org.springframework.web.client.*;
import java.time.Duration;
import java.net.http.HttpClient;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import io.github.resilience4j.retry.RetryRegistry;
import io.github.resilience4j.circuitbreaker.CircuitBreakerRegistry;
import io.github.resilience4j.ratelimiter.RateLimiterRegistry;
import io.github.resilience4j.retry.Retry;
import io.github.resilience4j.circuitbreaker.CircuitBreaker;
import io.github.resilience4j.ratelimiter.RateLimiter;
import java.util.function.Supplier;
import tn.esprit.events.contracts.ParticipantView;

@Component
public class ParticipantClient {
 private static final String PARTICIPANTS_POLICY="participants";
 private final RestTemplate http;
 private final String baseUrl;
 private final Retry retry;
 private final CircuitBreaker breaker;
 private final RateLimiter limiter;
 public ParticipantClient(RestTemplate http, @Value("${demo.participant-base-url:http://participant-service}") String baseUrl,
      RetryRegistry retries, CircuitBreakerRegistry breakers, RateLimiterRegistry limiters) {
  this.http=http; this.baseUrl=baseUrl; this.retry=retries.retry(PARTICIPANTS_POLICY);
  this.breaker=breakers.circuitBreaker(PARTICIPANTS_POLICY); this.limiter=limiters.rateLimiter(PARTICIPANTS_POLICY);
 }
 public ParticipantView require(UUID id) { return require(id,"none"); }
 public ParticipantView require(UUID id,String fault) {
  // One permission per incoming request. Breaker counts a logical call after its retries.
  Supplier<ParticipantView> retried=Retry.decorateSupplier(retry,() -> fetch(id,fault));
  Supplier<ParticipantView> guarded=CircuitBreaker.decorateSupplier(breaker,retried);
  return RateLimiter.decorateSupplier(limiter,guarded).get();
 }
 private ParticipantView fetch(UUID id,String fault) {
  try {
   HttpHeaders headers=new HttpHeaders(); headers.set("X-Demo-Fault",fault);
   ParticipantView p=http.exchange(baseUrl+"/participants/"+id,HttpMethod.GET,
      new HttpEntity<>(headers),ParticipantView.class).getBody();
   if (p==null || !id.equals(p.id()) || p.nom()==null || p.nom().isBlank() ||
       p.prenom()==null || p.prenom().isBlank() || p.instanceId()==null) {
    throw new ParticipantUnavailableException("Invalid participant response");
   }
   return p;
  } catch (HttpClientErrorException.NotFound e) {
   throw new ParticipantNotFoundException();
  } catch (RestClientException | IllegalStateException e) {
   throw new ParticipantUnavailableException("Participant service unavailable",e);
  }
 }
}
@Configuration
class ParticipantHttpConfiguration {
 @Bean @LoadBalanced RestTemplate participantRestTemplate(RestTemplateBuilder builder) {
  // Apache HttpClient's default 503 retry would double Resilience4j's attempts.
  HttpClient client=HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(1)).build();
  JdkClientHttpRequestFactory requests=new JdkClientHttpRequestFactory(client);
  requests.setReadTimeout(Duration.ofSeconds(5));
  return builder.requestFactory(() -> requests).build();
 }
}
