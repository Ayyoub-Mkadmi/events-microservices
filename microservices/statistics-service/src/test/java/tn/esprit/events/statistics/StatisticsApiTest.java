package tn.esprit.events.statistics;
import org.junit.jupiter.api.*;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.*;
import java.time.LocalDate;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;
import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.*;
import static org.mockito.ArgumentMatchers.*;
import tn.esprit.events.support.BusinessClient;
import tn.esprit.events.contracts.*;

@SpringBootTest
@AutoConfigureMockMvc
class StatisticsApiTest {
 @Autowired MockMvc mvc;
 @Autowired ObjectMapper json;
 @MockitoBean BusinessClient clients;
 
 @Autowired SnapshotRepository snapshots;
 @BeforeEach void clean() {
  snapshots.deleteAll();
  when(clients.get(eq("event-service"),anyString(),eq(PlatformSummary.class))).thenReturn(
      new PlatformSummary(2,0,3,0,java.math.BigDecimal.ZERO,0,0));
  when(clients.get(eq("participant-service"),anyString(),eq(PlatformSummary.class))).thenReturn(PlatformSummary.participants(4));
  when(clients.get(eq("logistics-service"),anyString(),eq(PlatformSummary.class))).thenReturn(
      new PlatformSummary(0,0,0,2,new java.math.BigDecimal("7.05"),0,0));
  when(clients.get(eq("feedback-service"),anyString(),eq(PlatformSummary.class))).thenReturn(
      new PlatformSummary(0,0,0,0,java.math.BigDecimal.ZERO,2,4.5));
 }
 @Test void computesActualSourceMeasuresWithoutPersistingLiveReads() throws Exception {
  mvc.perform(get("/statistics/live")).andExpect(status().isOk())
    .andExpect(jsonPath("$.events").value(2)).andExpect(jsonPath("$.participants").value(4))
    .andExpect(jsonPath("$.registrations").value(3)).andExpect(jsonPath("$.reservedCost").value(7.05))
    .andExpect(jsonPath("$.averageRating").value(4.5)).andExpect(jsonPath("$.id").isEmpty());
  assertThat(snapshots.count()).isZero();
 }
 @Test void snapshotRemainsReadableWhenSourcesFail() throws Exception {
  mvc.perform(post("/statistics/snapshots")).andExpect(status().isCreated());
  when(clients.get(anyString(),anyString(),eq(PlatformSummary.class)))
      .thenThrow(new tn.esprit.events.support.BusinessUnavailableException());
  mvc.perform(get("/statistics/live")).andExpect(status().isServiceUnavailable());
  mvc.perform(get("/statistics/latest")).andExpect(status().isOk()).andExpect(jsonPath("$.reservedCost").value(7.05));
  mvc.perform(post("/statistics/snapshots")).andExpect(status().isServiceUnavailable());
  assertThat(snapshots.count()).isEqualTo(1);
 }
 @Test void missingSnapshotAndBadPaginationAreExplicit() throws Exception {
  mvc.perform(get("/statistics/latest")).andExpect(status().isNotFound());
  mvc.perform(get("/statistics/snapshots?size=99")).andExpect(status().isBadRequest());
 }

}
