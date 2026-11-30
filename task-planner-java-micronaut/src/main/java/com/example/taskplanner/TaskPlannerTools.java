package com.example.taskplanner;

import dev.langchain4j.agent.tool.P;
import jakarta.inject.Singleton;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.time.format.DateTimeParseException;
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
            description = "Create a task with a description, an exact priority (LOW, MEDIUM, or HIGH), and a YYYY-MM-DDTHH:MM:SS due_date. Use only exact user-supplied priority and timestamp values. Never map or substitute unsupported priority labels to LOW, MEDIUM, or HIGH. Never guess or convert relative dates.")
    @dev.langchain4j.agent.tool.Tool(
            name = "create_task",
            value = "Create a task with a description, an exact priority (LOW, MEDIUM, or HIGH), and a YYYY-MM-DDTHH:MM:SS due_date. Use only exact user-supplied priority and timestamp values. Never map or substitute unsupported priority labels to LOW, MEDIUM, or HIGH. Never guess or convert relative dates.")
    public String createTask(
            @P("Task description.") String description,
            @P("Exact user-supplied priority: LOW, MEDIUM, or HIGH. Never map or substitute unsupported priority labels to LOW, MEDIUM, or HIGH.")
                    String priority,
            @P("Explicit user-supplied due date in ISO-8601 format (YYYY-MM-DDTHH:MM:SS), for example 2026-12-01T14:30:00. Never guess or convert relative dates.")
                    String due_date) {
        if (due_date == null || due_date.isBlank()) {
            return "Error: Invalid due_date '" + due_date + "'. Use ISO-8601 format YYYY-MM-DDTHH:MM:SS.";
        }
        LocalDateTime parsedDueDate;
        try {
            parsedDueDate = LocalDateTime.parse(due_date.trim());
        } catch (DateTimeParseException exc) {
            return "Error: Invalid due_date '" + due_date + "'. Use ISO-8601 format YYYY-MM-DDTHH:MM:SS.";
        }
        try {
            TaskItem created = client.createTask(description, priority, parsedDueDate);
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
