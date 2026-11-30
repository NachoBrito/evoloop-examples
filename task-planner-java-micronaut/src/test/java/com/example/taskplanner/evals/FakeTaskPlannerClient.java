package com.example.taskplanner.evals;

import com.example.taskplanner.TaskItem;
import com.example.taskplanner.TaskPlannerClient;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Deterministic fake that implements {@link TaskPlannerClient} with fault injection.
 */
public class FakeTaskPlannerClient implements TaskPlannerClient {

    public static final List<TaskItem> DEFAULT_FIXTURES = List.of(
            new TaskItem("TASK-101", "Submit quarterly budget report", "HIGH", LocalDateTime.of(2026, 12, 5, 17, 0, 0)),
            new TaskItem("TASK-102", "Review API migration pull requests", "MEDIUM", LocalDateTime.of(2026, 12, 2, 11, 30, 0)));

    private final String failMode;
    private final List<TaskItem> tasks;
    private final List<Map<String, Object>> callLog = new ArrayList<>();
    private int nextTaskNumber;

    public FakeTaskPlannerClient() {
        this(null, DEFAULT_FIXTURES);
    }

    public FakeTaskPlannerClient(String failMode) {
        this(failMode, DEFAULT_FIXTURES);
    }

    public FakeTaskPlannerClient(String failMode, List<TaskItem> initialTasks) {
        this.failMode = failMode;
        this.tasks = new ArrayList<>(initialTasks == null ? List.of() : initialTasks);
        this.nextTaskNumber = 101 + this.tasks.size();
    }

    public List<Map<String, Object>> callLog() {
        return Collections.unmodifiableList(callLog);
    }

    private void checkFaults() {
        if ("service_outage".equals(failMode)) {
            throw new IllegalStateException("Simulated task service outage.");
        }
    }

    @Override
    public List<TaskItem> listTasks() {
        callLog.add(Map.of("method", "list_tasks"));
        checkFaults();
        return List.copyOf(tasks);
    }

    @Override
    public TaskItem createTask(String description, String priority, LocalDateTime dueDate) {
        Map<String, Object> entry = new LinkedHashMap<>();
        entry.put("method", "create_task");
        entry.put("description", description == null ? "" : description);
        entry.put("priority", priority == null ? "" : priority);
        entry.put("due_date", dueDate == null ? "" : dueDate.toString());
        callLog.add(Collections.unmodifiableMap(entry));
        checkFaults();

        String cleanDescription = TaskItem.normalizeDescription(description);
        String cleanPriority = TaskItem.normalizePriority(priority);
        LocalDateTime validDueDate = TaskItem.requireDueDate(dueDate);
        String id = "TASK-" + (nextTaskNumber++);
        TaskItem created = new TaskItem(id, cleanDescription, cleanPriority, validDueDate);
        tasks.add(created);
        return created;
    }
}
