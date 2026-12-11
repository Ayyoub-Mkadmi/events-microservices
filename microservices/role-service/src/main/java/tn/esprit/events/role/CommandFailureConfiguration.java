package tn.esprit.events.role;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.axonframework.config.ConfigurerModule;
import org.axonframework.commandhandling.CommandExecutionException;
import org.axonframework.modelling.command.AggregateNotFoundException;
import tn.esprit.events.role.RoleMessages.CommandFailure;

/** Preserve stable business codes when Axon Server serializes a command failure. */
@Configuration
public class CommandFailureConfiguration {
 @Bean ConfigurerModule roleCommandFailures() {
  return configurer -> configurer.onInitialize(configuration -> configuration.onStart(() -> configuration.commandBus().registerHandlerInterceptor((unit,chain) -> {
   try { return chain.proceed(); }
   catch (AggregateNotFoundException error) {
    throw new CommandExecutionException("Role profile absent",error,new CommandFailure("ROLE_NOT_FOUND"));
   }
  })));
 }
}
