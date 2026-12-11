package tn.esprit.events.support;
import java.time.Duration;
import java.net.http.HttpClient;
import org.springframework.context.annotation.*;
import org.springframework.boot.web.client.RestTemplateBuilder;
import org.springframework.cloud.client.loadbalancer.LoadBalanced;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.web.client.RestTemplate;
import io.github.resilience4j.retry.RetryRegistry;
import io.github.resilience4j.circuitbreaker.CircuitBreakerRegistry;

@Configuration
@Import(BusinessErrors.class)
public class BusinessSupportConfiguration {
 @Bean @LoadBalanced
 RestTemplate businessRestTemplate(RestTemplateBuilder builder) {
  var factory=new JdkClientHttpRequestFactory(
      HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(2)).build());
  factory.setReadTimeout(Duration.ofSeconds(5));
  return builder.requestFactory(()->factory).build();
 }
 @Bean BusinessClient businessClient(RestTemplate http,RetryRegistry retries,CircuitBreakerRegistry circuits) {
  return new BusinessClient(http,retries,circuits);
 }
}
