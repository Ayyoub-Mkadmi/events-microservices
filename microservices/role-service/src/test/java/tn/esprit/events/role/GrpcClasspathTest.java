package tn.esprit.events.role;

import io.grpc.Metadata;
import org.junit.jupiter.api.Test;
import static org.assertj.core.api.Assertions.assertThat;

/** Exercise gRPC's Guava-dependent path even when integration tests disable Axon Server. */
class GrpcClasspathTest {
 @Test void connectorCanConstructAndUseGrpcMetadata() {
  Metadata.Key<String> key=Metadata.Key.of("x-classpath-proof",Metadata.ASCII_STRING_MARSHALLER);
  Metadata metadata=new Metadata();
  metadata.put(key,"compatible");
  assertThat(metadata.get(key)).isEqualTo("compatible");
 }
}
