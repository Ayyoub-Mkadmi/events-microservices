package tn.esprit.events.role;

import java.util.Map;
import org.springframework.boot.actuate.info.Info;
import org.springframework.boot.actuate.info.InfoContributor;
import org.springframework.context.ApplicationContext;
import org.springframework.core.env.Environment;
import org.springframework.stereotype.Component;
import org.springframework.cloud.client.loadbalancer.RetryLoadBalancerInterceptor;
import io.github.resilience4j.retry.RetryRegistry;
import io.github.resilience4j.ratelimiter.RateLimiterRegistry;

/** Non-secret evidence of the effective policy, rather than just its YAML declaration. */
@Component
public class RuntimePolicyInfo implements InfoContributor {
 private final Environment environment;
 private final ApplicationContext context;
 private final RetryRegistry retries;
 private final RateLimiterRegistry limiters;
 public RuntimePolicyInfo(Environment environment,ApplicationContext context,
       RetryRegistry retries,RateLimiterRegistry limiters) {
  this.environment=environment; this.context=context; this.retries=retries; this.limiters=limiters;
 }
 @Override public void contribute(Info.Builder builder) {
  builder.withDetail("participantsPolicy",Map.of(
    "configSource",environment.getProperty("demo.config-source","local-test"),
    "retryAttempts",retries.retry("participants").getRetryConfig().getMaxAttempts(),
    "rateLimitPerSecond",limiters.rateLimiter("participants").getRateLimiterConfig().getLimitForPeriod(),
    "loadBalancerRetryEnabled",environment.getProperty("spring.cloud.loadbalancer.retry.enabled",Boolean.class,true),
    "retryingLoadBalancerInterceptors",context.getBeansOfType(RetryLoadBalancerInterceptor.class).size()));
 }
}
