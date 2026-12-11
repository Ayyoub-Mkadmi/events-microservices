package tn.esprit.events.gateway;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpMethod;
import org.springframework.security.config.annotation.web.reactive.EnableWebFluxSecurity;
import org.springframework.security.config.web.server.ServerHttpSecurity;
import org.springframework.security.core.userdetails.MapReactiveUserDetailsService;
import org.springframework.security.core.userdetails.User;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.web.server.SecurityWebFilterChain;

@Configuration
@EnableWebFluxSecurity
public class SecurityConfiguration {
 @Bean MapReactiveUserDetailsService users(@Value("${demo.security.username}") String username,
                                          @Value("${demo.security.password}") String password) {
  if (password.length() < 16) throw new IllegalStateException("DEMO_PASSWORD requires at least 16 characters");
  return new MapReactiveUserDetailsService(User.withUsername(username)
    .password("{bcrypt}"+new BCryptPasswordEncoder().encode(password)).roles("DEMO").build());
 }
 @Bean SecurityWebFilterChain security(ServerHttpSecurity http) {
  // Stateless API consumed by scripts/Postman; no browser session or cookies.
  return http.csrf(ServerHttpSecurity.CsrfSpec::disable)
    .authorizeExchange(exchanges -> exchanges
      .pathMatchers("/", "/index.html", "/actuator/health/**", "/actuator/prometheus").permitAll()
      .pathMatchers(HttpMethod.OPTIONS).permitAll()
      .anyExchange().authenticated())
    .httpBasic(basic -> {}).formLogin(ServerHttpSecurity.FormLoginSpec::disable).build();
 }
}
