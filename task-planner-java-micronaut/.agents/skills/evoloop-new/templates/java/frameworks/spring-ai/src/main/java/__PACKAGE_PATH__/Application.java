package __JAVA_PACKAGE__;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

/**
 * Minimal runnable Spring Boot + Spring AI application entrypoint for __PROJECT_NAME__.
 *
 * Run: mvn spring-boot:run   (or ./gradlew bootRun)
 */
@SpringBootApplication
public class Application {

    public static void main(String[] args) {
        SpringApplication.run(Application.class, args);
    }
}
