package __JAVA_PACKAGE__;

import io.micronaut.runtime.Micronaut;

/**
 * Minimal runnable Micronaut application entrypoint for __PROJECT_NAME__.
 *
 * Run: mvn mn:run   (or ./gradlew run)
 */
public class Application {

    public static void main(String[] args) {
        Micronaut.run(Application.class, args);
    }
}
