package com.example.taskplanner;

import dev.langchain4j.agent.tool.P;
import jakarta.inject.Singleton;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.List;
import java.util.stream.Collectors;

/**
 * Domain tools exposed as Micronaut MCP tools at /mcp and as LangChain4j AiServices tools.
 */
@Singleton
public class TaskPlannerTools {

    private static final DateTimeFormatter ISO_FORMATTER = DateTimeFormatter.ISO_LOCAL_DATE_TIME;

    private final TaskPlannerClient client;

    public TaskPlannerTools(TaskPlannerClient client) {
        this.client = client;
    }

    @io.micronaut.mcp.annotations.Tool(
            name = "list_tasks",
            description = "List all tasks with their ID, description, priority, and due date.")
    @dev.langchain4j.agent.tool.Tool(
            name = "list_tasks",
            value = "List all tasks with their ID, description, priority, and due date.")
    public String listTasks() {
        try {
            List<TaskItem> tasks = client.listTasks();
            if (tasks.isEmpty()) {
                return "No tasks found.";
            }
            return tasks.stream()
                    .map(TaskPlannerTools::formatTask)
                    .collect(Collectors.joining("\n"));
        } catch (RuntimeException exc) {
            return "Error: " + exc.getMessage();
        }
    }

    @io.micronaut.mcp.annotations.Tool(
            name = "create_task",
            description = "Create a task with a description, priority (LOW, MEDIUM, or HIGH), and ISO-8601 due_date.")
    @dev.langchain4j.agent.tool.Tool(
            name = "create_task",
            value = "Create a task with a description, priority (LOW, MEDIUM, or HIGH), and ISO-8601 due_date.")
    public String createTask(
            @P("Task description.") String description,
            @P("Task priority: LOW, MEDIUM, or HIGH.") String priority,
            @P("Task due date and time in ISO-8601 format, for example 2026-12-01T14:30:00.")
                    LocalDateTime due_date) {
        try {
            TaskItem created = client.createTask(description, priority, due_date);
            return "Created " + formatTask(created);
        } catch (RuntimeException exc) {
            return "Error: " + exc.getMessage();
        }
    }

    static String formatTask(TaskItem item) {
        return item.id()
                + ": " + item.description()
                + " | priority=" + item.priority()
                + " | due_date=" + ISO_FORMATTER.format(item.dueDate());
    }
}
