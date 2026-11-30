package com.example.taskplanner;

import io.micronaut.context.annotation.Factory;
import io.micronaut.context.annotation.Value;
import jakarta.inject.Singleton;

/**
 * Micronaut dependency injection factory that wires the client, memory, and agent beans.
 */
@Factory
public class TaskPlannerFactory {

    @Singleton
    public TaskPlannerClient domainClient() {
        return new DefaultTaskPlannerClient();
    }

    @Singleton
    public ConversationMemory conversationMemory() {
        return new ConversationMemory.InMemory();
    }

    @Singleton
    public TaskPlannerAgent domainAgent(
            TaskPlannerClient client,
            ConversationMemory memory,
            @Value("${llm.base-url:`http://localhost:8080/v1`}") String baseUrl,
            @Value("${llm.model:local-model}") String model,
            @Value("${llm.api-key:not-needed}") String apiKey) {
        return new TaskPlannerAgent(client, memory, baseUrl, model, apiKey);
    }
}
