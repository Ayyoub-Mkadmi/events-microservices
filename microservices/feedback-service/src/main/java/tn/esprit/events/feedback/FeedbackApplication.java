package tn.esprit.events.feedback;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Import;
import tn.esprit.events.support.BusinessSupportConfiguration;
@SpringBootApplication
@Import(BusinessSupportConfiguration.class)
public class FeedbackApplication { public static void main(String[] args) { SpringApplication.run(FeedbackApplication.class,args); } }
