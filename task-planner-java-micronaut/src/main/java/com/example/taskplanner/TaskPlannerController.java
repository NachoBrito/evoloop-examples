package com.example.taskplanner;

import io.micronaut.http.annotation.Body;
import io.micronaut.http.annotation.Controller;
import io.micronaut.http.annotation.Get;
import io.micronaut.http.annotation.Post;
import io.micronaut.serde.annotation.Serdeable;
import java.util.Map;

/**
 * Micronaut HTTP controller that exposes the Task Planner agent endpoints.
 */
@Controller("/api/task_planner")
public class TaskPlannerController {

    private final TaskPlannerAgent agent;

    public TaskPlannerController(TaskPlannerAgent agent) {
        this.agent = agent;
    }

    @Serdeable
    public record ChatRequest(String threadId, String message) {}

    @Serdeable
    public record ChatResponse(String threadId, String reply) {}

    @Get("/health")
    public Map<String, String> health() {
        return Map.of("status", "ok", "domain", "task_planner", "framework", "micronaut");
    }

    @Post("/chat")
    public ChatResponse chat(@Body ChatRequest request) {
        String tid = (request.threadId() == null || request.threadId().isBlank())
                ? "default"
                : request.threadId();
        String reply = agent.chat(tid, request.message());
        return new ChatResponse(tid, reply);
    }
}
