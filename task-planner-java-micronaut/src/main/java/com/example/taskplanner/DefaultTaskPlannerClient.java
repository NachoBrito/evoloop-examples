package com.example.taskplanner;

import java.time.LocalDateTime;
import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.atomic.AtomicInteger;

/**
 * Runnable in-memory client stub for the Task Planner service.
 * TODO(domain): Replace in-memory storage with a production database or external API.
 */
public class DefaultTaskPlannerClient implements TaskPlannerClient {

    private final List<TaskItem> tasks = new CopyOnWriteArrayList<>();
    private final AtomicInteger sequence = new AtomicInteger(0);

    @Override
    public List<TaskItem> listTasks() {
        return List.copyOf(tasks);
    }

    @Override
    public TaskItem createTask(String description, String priority, LocalDateTime dueDate) {
        String cleanDescription = TaskItem.normalizeDescription(description);
        String cleanPriority = TaskItem.normalizePriority(priority);
        LocalDateTime validDueDate = TaskItem.requireDueDate(dueDate);
        String id = "TASK-" + sequence.incrementAndGet();
        TaskItem created = new TaskItem(id, cleanDescription, cleanPriority, validDueDate);
        tasks.add(created);
        return created;
    }
}
