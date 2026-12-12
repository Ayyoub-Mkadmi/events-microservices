package tn.esprit.events.support;
import java.time.Duration;
import org.junit.jupiter.api.Test;
import org.springframework.http.*;
import org.springframework.web.client.RestTemplate;
import org.springframework.test.web.client.MockRestServiceServer;
import io.github.resilience4j.retry.*;
import io.github.resilience4j.circuitbreaker.*;
import tn.esprit.events.contracts.PlatformSummary;
import static org.assertj.core.api.Assertions.*;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.*;

class BusinessClientTest {
 BusinessClient client(RestTemplate http) {
  var retry=RetryRegistry.of(RetryConfig.custom().maxAttempts(3).waitDuration(Duration.ofMillis(1))
      .retryExceptions(BusinessUnavailableException.class).build());
  return new BusinessClient(http,retry,CircuitBreakerRegistry.ofDefaults());
 }
 @Test void exactlyThreeAttemptsForUnavailableGet() {
  var http=new RestTemplate();var server=MockRestServiceServer.bindTo(http).build();
  for(int i=0;i<3;i++)server.expect(requestTo("http://event-service/events/summary")).andRespond(withServerError());
  var subject=client(http);
  assertThatThrownBy(()->subject.get("event-service","/events/summary",PlatformSummary.class))
      .isInstanceOf(BusinessUnavailableException.class);
  server.verify();
 }
 @Test void missingResourceIsNotRetried() {
  var http=new RestTemplate();var server=MockRestServiceServer.bindTo(http).build();
  server.expect(requestTo("http://event-service/events/missing")).andRespond(withResourceNotFound());
  var subject=client(http);
  assertThatThrownBy(()->subject.get("event-service","/events/missing",PlatformSummary.class))
      .isInstanceOf(org.springframework.web.server.ResponseStatusException.class);
  server.verify();
 }
 @Test void decodesTheActualSourceSummary() {
  var http=new RestTemplate();var server=MockRestServiceServer.bindTo(http).build();
  server.expect(requestTo("http://participant-service/participants/summary"))
    .andRespond(withSuccess("{\"events\":0,\"participants\":7,\"registrations\":0,\"resources\":0,\"reservedCost\":0,\"feedback\":0,\"averageRating\":0}",MediaType.APPLICATION_JSON));
  assertThat(client(http).get("participant-service","/participants/summary",PlatformSummary.class).participants()).isEqualTo(7);
  server.verify();
 }
}
