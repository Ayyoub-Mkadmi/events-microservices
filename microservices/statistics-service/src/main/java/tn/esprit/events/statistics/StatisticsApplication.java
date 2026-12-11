package tn.esprit.events.statistics;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Import;
import tn.esprit.events.support.BusinessSupportConfiguration;
@SpringBootApplication
@Import(BusinessSupportConfiguration.class)
public class StatisticsApplication { public static void main(String[] args) { SpringApplication.run(StatisticsApplication.class,args); } }
