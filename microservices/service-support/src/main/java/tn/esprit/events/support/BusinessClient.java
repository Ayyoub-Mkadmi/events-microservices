package tn.esprit.events.support;
import java.util.function.Supplier;
import org.springframework.web.client.*;
import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;
import io.github.resilience4j.retry.RetryRegistry;
import io.github.resilience4j.circuitbreaker.CircuitBreakerRegistry;

public class BusinessClient {
 private final RestTemplate http;
 private final RetryRegistry retries;
 private final CircuitBreakerRegistry circuits;
 public BusinessClient(RestTemplate http,RetryRegistry retries,CircuitBreakerRegistry circuits) {
  this.http=http;this.retries=retries;this.circuits=circuits;
 }
 /** Only idempotent GETs are retried. No implicit transport/status retries. */
 public <T> T get(String service,String path,Class<T> type) {
  Supplier<T> call=()->{
   try {
    T body=http.getForObject("http://"+service+path,type);
    if(body==null)throw new BusinessUnavailableException();
    return body;
   } catch(HttpClientErrorException failure) {
    if(failure.getStatusCode().value()==404)
     throw new ResponseStatusException(HttpStatus.NOT_FOUND,"Ressource liée absente");
    if(failure.getStatusCode().value()==409)
     throw new ResponseStatusException(HttpStatus.CONFLICT,"État métier incompatible");
    throw new BusinessUnavailableException();
   } catch(RestClientException failure) { throw new BusinessUnavailableException(); }
  };
  return circuits.circuitBreaker(service).executeSupplier(
      ()->retries.retry(service).executeSupplier(call));
 }
}
