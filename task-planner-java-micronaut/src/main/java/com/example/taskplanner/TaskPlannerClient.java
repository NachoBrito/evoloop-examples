package com.example.taskplanner;

import java.time.LocalDateTime;
import java.util.List;

/**
 * External service interface that hides real APIs so evaluations inject deterministic fakes.
 */
public interface TaskPlannerClient {

    /**
     * Return all tasks from the task store.
     */
    List<TaskItem> listTasks();

    /**
     * Validate inputs, create one task, and return the stored task item.
     */
    TaskItem createTask(String description, String priority, LocalDateTime dueDate);
}
