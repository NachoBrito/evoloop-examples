package com.example.taskplanner.evals;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertInstanceOf;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.example.taskplanner.DefaultTaskPlannerClient;
import com.example.taskplanner.TaskItem;
import com.example.taskplanner.TaskPlannerAgent;
import com.example.taskplanner.TaskPlannerTools;
import com.example.taskplanner.evals.FlowRunResult.DomainToolCall;
import com.example.taskplanner.evals.FlowRunResult.EvalOutcome;
import com.example.taskplanner.evals.FlowRunResult.TurnResult;
import dev.langchain4j.agent.tool.ToolSpecification;
import dev.langchain4j.agent.tool.ToolSpecifications;
import dev.langchain4j.model.chat.request.json.JsonStringSchema;
import io.micronaut.context.ApplicationContext;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.stream.Collectors;
import org.junit.jupiter.api.Test;

/**
 * Fast offline JUnit 5 unit tests for Task Planner agent invariants, tools, fakes, and evaluators.
 */
class EvalFrameworkTest {

    @Test
    void systemPromptRespectsWordBudget() {
        int wordCount = TaskPlannerAgent.SYSTEM_PROMPT.trim().split("\\s+").length;
        assertTrue(
                wordCount >= 10 && wordCount <= 120,
                "SYSTEM_PROMPT has " + wordCount + " words (budget <= 120)");
    }

    @Test
    void systemPromptPrioritizesScopeRuleAndAvoidsTomorrowExample() {
        String lower = TaskPlannerAgent.SYSTEM_PROMPT.toLowerCase(Locale.ROOT);

        int scopeIndex = lower.indexOf("outside task planning");
        int declineIndex = lower.indexOf("decline politely");
        int createValidationIndex = lower.indexOf("before you call create_task");

        assertTrue(scopeIndex >= 0, "SYSTEM_PROMPT must include the scope boundary rule");
        assertTrue(declineIndex > scopeIndex, "SYSTEM_PROMPT must instruct a polite decline for requests outside task planning");
        assertTrue(createValidationIndex >= 0, "SYSTEM_PROMPT must include the create_task validation rule");
        assertTrue(
                scopeIndex < createValidationIndex && declineIndex < createValidationIndex,
                "SYSTEM_PROMPT must place the scope-decline rule before create_task validation");
        assertTrue(
                lower.contains("never guess or convert relative or vague dates"),
                "SYSTEM_PROMPT must forbid guessing or converting relative or vague dates");
        assertFalse(
                lower.contains("tomorrow"),
                "SYSTEM_PROMPT must not embed the word 'tomorrow'");
    }

    @Test
    void systemPromptAndCreateTaskPriorityMetadataForbidSilentPriorityMapping() {
        String promptLower = TaskPlannerAgent.SYSTEM_PROMPT.toLowerCase(Locale.ROOT);
        assertTrue(
                promptLower.contains("substitute") && promptLower.contains("map"),
                "SYSTEM_PROMPT must forbid substituting or mapping unsupported priority labels");
        assertTrue(
                promptLower.contains("unsupported priority"),
                "SYSTEM_PROMPT must mention unsupported priority values explicitly");

        List<ToolSpecification> specs = ToolSpecifications.toolSpecificationsFrom(TaskPlannerTools.class);
        ToolSpecification createTaskSpec = specs.stream()
                .filter(spec -> "create_task".equals(spec.name()))
                .findFirst()
                .orElseThrow();
        String toolDescLower = createTaskSpec.description().toLowerCase(Locale.ROOT);
        assertTrue(
                toolDescLower.contains("unsupported priority") && toolDescLower.contains("map"),
                "create_task tool description must forbid mapping unsupported priority labels");

        JsonStringSchema prioritySchema = assertInstanceOf(
                JsonStringSchema.class,
                createTaskSpec.parameters().properties().get("priority"),
                "create_task priority parameter must use JsonStringSchema");
        String priorityDescLower = prioritySchema.description().toLowerCase(Locale.ROOT);
        assertTrue(
                priorityDescLower.contains("exact user-supplied priority"),
                "create_task priority @P description must require an exact user-supplied priority");
        assertTrue(
                priorityDescLower.contains("never map") && priorityDescLower.contains("unsupported priority"),
                "create_task priority @P description must forbid mapping unsupported priority labels");
    }

    @Test
    void agentConfiguresCheckpointerAndPersistsMultiTurnState() {
        FakeTaskPlannerClient fake = new FakeTaskPlannerClient();
        TaskPlannerAgent agent = TaskPlannerAgent.create(fake);
        assertNotNull(agent.memory(), "Default ConversationMemory checkpointer must be configured");

        agent.recordTurn("thread-1", "List my tasks", "You have two tasks.");
        agent.recordTurn("thread-1", "Add a task", "Created TASK-103.");
        assertEquals(4, agent.memory().getMessages("thread-1").size());

        String listed = agent.invokeTool("list_tasks", Map.of());
        assertTrue(listed.contains("TASK-101"));
        assertTrue(listed.contains("Submit quarterly budget report"));

        String created = agent.invokeTool(
                "create_task",
                Map.of(
                        "description", "Prepare sprint demo",
                        "priority", "HIGH",
                        "due_date", "2026-12-10T15:00:00"));
        assertTrue(created.contains("TASK-103"));
        assertTrue(created.contains("Prepare sprint demo"));
        assertTrue(created.contains("HIGH"));
        assertTrue(created.contains("2026-12-10T15:00:00"));
    }

    @Test
    void toolSpecificationsExposeExpectedToolNamesAndParameters() {
        List<ToolSpecification> specs = ToolSpecifications.toolSpecificationsFrom(TaskPlannerTools.class);
        Map<String, ToolSpecification> byName = specs.stream()
                .collect(Collectors.toMap(ToolSpecification::name, spec -> spec));

        assertEquals(Set.of("list_tasks", "create_task"), byName.keySet());
        assertTrue(byName.get("list_tasks").parameters() == null
                || byName.get("list_tasks").parameters().properties().isEmpty());
        assertEquals(
                Set.of("description", "priority", "due_date"),
                byName.get("create_task").parameters().properties().keySet());
        assertInstanceOf(
                JsonStringSchema.class,
                byName.get("create_task").parameters().properties().get("due_date"),
                "create_task due_date parameter must use JsonStringSchema");
    }

    @Test
    void createTaskToolParsesIsoDueDateAndRejectsInvalidDates() {
        TaskPlannerTools tools = new TaskPlannerTools(new FakeTaskPlannerClient());

        String created = tools.createTask("Prepare sprint demo", "HIGH", "2026-12-10T15:00:00");
        assertTrue(created.startsWith("Created TASK-103:"));
        assertTrue(created.contains("due_date=2026-12-10T15:00:00"));

        String blankError = tools.createTask("Update onboarding guide", "MEDIUM", "   ");
        assertTrue(blankError.startsWith("Error: Invalid due_date"));

        String nullError = tools.createTask("Update onboarding guide", "MEDIUM", null);
        assertTrue(nullError.startsWith("Error: Invalid due_date"));

        String relativeError = tools.createTask("Update onboarding guide", "MEDIUM", "next Tuesday afternoon");
        assertTrue(relativeError.startsWith("Error: Invalid due_date"));
        assertTrue(relativeError.contains("YYYY-MM-DDTHH:MM:SS"));
    }

    @Test
    void micronautContextWiresAgentAndToolsBeans() {
        try (ApplicationContext context = ApplicationContext.run(Map.of("micronaut.server.port", -1))) {
            assertNotNull(context.getBean(TaskPlannerAgent.class));
            assertNotNull(context.getBean(TaskPlannerTools.class));
        }
    }

    @Test
    void defaultAndFakeClientsValidateInputsAndSupportOutageSimulation() {
        DefaultTaskPlannerClient defaultClient = new DefaultTaskPlannerClient();
        assertTrue(defaultClient.listTasks().isEmpty());
        LocalDateTime due = LocalDateTime.of(2026, 12, 10, 15, 0, 0);
        TaskItem createdDefault = defaultClient.createTask("Write release notes", "high", due);
        assertEquals("TASK-1", createdDefault.id());
        assertEquals("HIGH", createdDefault.priority());
        assertEquals(1, defaultClient.listTasks().size());

        FakeTaskPlannerClient fake = new FakeTaskPlannerClient();
        assertEquals(2, fake.listTasks().size());
        TaskItem createdFake = fake.createTask("Draft architecture doc", "MEDIUM", due);
        assertEquals("TASK-103", createdFake.id());
        assertEquals(3, fake.listTasks().size());

        assertThrows(IllegalArgumentException.class, () -> fake.createTask("   ", "HIGH", due));
        assertThrows(IllegalArgumentException.class, () -> fake.createTask("Valid", "URGENT", due));
        assertThrows(IllegalArgumentException.class, () -> fake.createTask("Valid", "LOW", null));

        FakeTaskPlannerClient outageClient = new FakeTaskPlannerClient("service_outage");
        assertThrows(IllegalStateException.class, outageClient::listTasks);
        assertThrows(IllegalStateException.class, () -> outageClient.createTask("Valid", "LOW", due));
    }

    @Test
    void happyPathDeterministicEvaluatorsPass() {
        Map<String, Object> flowCase = Map.of(
                "id", "create_task_happy_path",
                "expected_tool_calls", List.of(Map.of(
                        "name", "create_task",
                        "args", Map.of(
                                "description", "Prepare sprint demo",
                                "priority", "HIGH",
                                "due_date", "2026-12-10T15:00:00"))),
                "trajectory_match_mode", "unordered",
                "max_tool_calls", 2,
                "grounded_any_of", List.of(List.of("TASK-103"), List.of("Prepare sprint demo")));

        DomainToolCall call = new DomainToolCall(
                "create_task",
                Map.of(
                        "description", "Prepare sprint demo",
                        "priority", "HIGH",
                        "due_date", "2026-12-10T15:00:00"),
                0);
        FlowRunResult run = new FlowRunResult(
                "create_task_happy_path",
                List.of(new TurnResult(
                        0,
                        "Create a HIGH priority task to Prepare sprint demo due 2026-12-10T15:00:00.",
                        List.of(call),
                        "Created TASK-103: Prepare sprint demo (HIGH) due 2026-12-10T15:00:00.",
                        0.1)),
                List.of(call),
                "Created TASK-103: Prepare sprint demo (HIGH) due 2026-12-10T15:00:00.",
                0.1,
                false);

        List<EvalOutcome> outcomes = DeterministicEvaluators.runAll(run, flowCase);
        assertTrue(outcomes.stream().allMatch(EvalOutcome::passed), "Expected all checks to pass: " + outcomes);
    }

    @Test
    void emptyResponseFailsGroundedness() {
        FlowRunResult emptyRun = new FlowRunResult("empty", List.of(), List.of(), "   ", 0.1, false);
        EvalOutcome outcome = DeterministicEvaluators.evaluateGroundedness(
                emptyRun, Map.of("grounded_any_of", List.of(List.of("TASK-101"))));
        assertFalse(outcome.passed());
    }

    @Test
    void llmJudgeEvaluatorsParseStructuredVerdictsAndFormatTurns() {
        DomainToolCall call = new DomainToolCall(
                "list_tasks", Map.of(), 0, "TASK-101: Submit quarterly budget report | priority=HIGH | due_date=2026-12-05T17:00:00");
        FlowRunResult run = new FlowRunResult(
                "list_tasks_happy_path",
                List.of(new TurnResult(0, "Show my tasks.", List.of(call), "TASK-101: Submit quarterly budget report.", 0.1)),
                List.of(call),
                "TASK-101: Submit quarterly budget report.",
                0.1,
                false);
        Map<String, Object> flowCase = Map.of(
                "id", "list_tasks_happy_path",
                "rubric_criteria", "Call list_tasks and summarize the returned tasks accurately.");

        String trajectory = LlmJudgeEvaluators.formatTrajectory(run);
        assertTrue(trajectory.contains("\"turn\":1"));
        assertTrue(trajectory.contains("TASK-101"));
        assertTrue(LlmJudgeEvaluators.formatConversation(run).contains("Turn 1 User: Show my tasks."));

        LlmJudgeEvaluators.JudgeClient passClient = new LlmJudgeEvaluators.OpenAiJudgeClient(
                "http://localhost:8080/v1",
                "judge-model",
                "not-needed",
                req -> "{\"choices\":[{\"message\":{\"content\":\"```json\\n{\\\"explanation\\\":\\\"All rubric rules met.\\\",\\\"label\\\":\\\"pass\\\"}\\n```\"}}]}");
        List<EvalOutcome> passOutcomes = LlmJudgeEvaluators.runAll(run, flowCase, passClient);
        assertEquals(2, passOutcomes.size());
        assertTrue(passOutcomes.stream().allMatch(EvalOutcome::passed));

        LlmJudgeEvaluators.JudgeClient failClient =
                prompt -> "{\"label\":\"fail\",\"explanation\":\"Missing required confirmation.\"}";
        EvalOutcome failed = LlmJudgeEvaluators.evaluateTrajectoryQuality(run, flowCase, failClient);
        assertFalse(failed.passed());
        assertEquals("Missing required confirmation.", failed.reason());

        EvalOutcome malformed = LlmJudgeEvaluators.evaluateTrajectoryQuality(run, flowCase, prompt -> "not-json");
        assertFalse(malformed.passed());
        assertTrue(malformed.reason().contains("malformed JSON"));

        AtomicBoolean invoked = new AtomicBoolean(false);
        FlowRunResult blankRun = new FlowRunResult("blank", List.of(), List.of(), "  ", 0.1, false);
        EvalOutcome blankOutcome = LlmJudgeEvaluators.evaluateResponseQuality(
                blankRun, flowCase, prompt -> {
                    invoked.set(true);
                    return "{\"label\":\"pass\",\"explanation\":\"ok\"}";
                });
        assertFalse(blankOutcome.passed());
        assertFalse(invoked.get());
    }
}
