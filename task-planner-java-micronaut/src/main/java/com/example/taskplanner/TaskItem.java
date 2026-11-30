package com.example.taskplanner;

import io.micronaut.serde.annotation.Serdeable;
import java.time.LocalDateTime;
import java.util.Locale;
import java.util.Set;

/**
 * Immutable task item that Task Planner client operations return.
 */
@Serdeable
public record TaskItem(
        String id,
        String description,
        String priority,
        LocalDateTime dueDate) {

    public static final Set<String> VALID_PRIORITIES = Set.of("LOW", "MEDIUM", "HIGH");

    /**
     * Validate and normalize a task priority value.
     */
    public static String normalizePriority(String priority) {
        if (priority == null || priority.isBlank()) {
            throw new IllegalArgumentException("Priority must be LOW, MEDIUM, or HIGH.");
        }
        String normalized = priority.trim().toUpperCase(Locale.ROOT);
        if (!VALID_PRIORITIES.contains(normalized)) {
            throw new IllegalArgumentException(
                    "Invalid priority '" + priority + "'. Priority must be LOW, MEDIUM, or HIGH.");
        }
        return normalized;
    }

    /**
     * Validate and trim a task description.
     */
    public static String normalizeDescription(String description) {
        if (description == null || description.isBlank()) {
            throw new IllegalArgumentException("Task description must not be empty.");
        }
        return description.trim();
    }

    /**
     * Validate that a due date is present.
     */
    public static LocalDateTime requireDueDate(LocalDateTime dueDate) {
        if (dueDate == null) {
            throw new IllegalArgumentException("Due date must not be null.");
        }
        return dueDate;
    }
}
