package com.example.taskplanner;

import io.micronaut.runtime.Micronaut;

/**
 * Runnable Micronaut application entrypoint for task-planner-java-micronaut.
 * Run with: mvn mn:run
 */
public class Application {

    public static void main(String[] args) {
        Micronaut.run(Application.class, args);
    }
}
