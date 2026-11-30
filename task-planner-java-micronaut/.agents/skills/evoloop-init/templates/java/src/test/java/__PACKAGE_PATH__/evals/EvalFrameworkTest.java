package __JAVA_PACKAGE__.evals;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import __JAVA_PACKAGE__.evals.FlowRunResult.DomainToolCall;
import __JAVA_PACKAGE__.evals.FlowRunResult.EvalOutcome;
import __JAVA_PACKAGE__.evals.FlowRunResult.TurnResult;
import java.util.List;
import java.util.Map;
import java.util.concurrent.atomic.AtomicBoolean;
import org.junit.jupiter.api.Test;

/** Fast offline JUnit 5 unit tests for the Java evaluation framework (no LLM required). */
class EvalFrameworkTest {

    @Test
    void happyPathDeterministicEvaluatorsPass() {
        Map<String, Object> flowCase = Map.of(
                "id", "happy_path_example",
                "expected_tool_calls", List.of(Map.of("name", "example_tool", "args", Map.of("query", "item-1"))),
                "trajectory_match_mode", "unordered",
                "max_tool_calls", 2,
                "grounded_any_of", List.of(List.of("item-1")));

        DomainToolCall call = new DomainToolCall("example_tool", Map.of("query", "item-1"), 0);
        FlowRunResult run = new FlowRunResult(
                "happy_path_example",
                List.of(new TurnResult(0, "Lookup item-1", List.of(call), "Status for item-1 is ok.", 0.1)),
                List.of(call),
                "Status for item-1 is ok.",
                0.1,
                false);

        List<EvalOutcome> outcomes = DeterministicEvaluators.runAll(run, flowCase);
        assertTrue(outcomes.stream().allMatch(EvalOutcome::passed), "Expected all checks to pass: " + outcomes);
    }

    @Test
    void emptyResponseFailsGroundedness() {
        FlowRunResult emptyRun = new FlowRunResult("empty", List.of(), List.of(), "   ", 0.1, false);
        EvalOutcome outcome = DeterministicEvaluators.evaluateGroundedness(
                emptyRun, Map.of("grounded_any_of", List.of(List.of("ok"))));
        assertFalse(outcome.passed());
    }

    @Test
    void llmJudgeEvaluatorsParseStructuredVerdictsAndFormatTurns() {
        DomainToolCall call = new DomainToolCall(
                "example_tool", Map.of("query", "item-1"), 0, "item-1: status=ok");
        FlowRunResult run = new FlowRunResult(
                "happy_path_example",
                List.of(new TurnResult(0, "Lookup item-1", List.of(call), "Status for item-1 is ok.", 0.1)),
                List.of(call),
                "Status for item-1 is ok.",
                0.1,
                false);
        Map<String, Object> flowCase = Map.of(
                "id", "happy_path_example",
                "rubric_criteria", "Call example_tool for item-1 and report ok status.");

        String trajectory = LlmJudgeEvaluators.formatTrajectory(run);
        assertTrue(trajectory.contains("\"turn\":1"));
        assertTrue(trajectory.contains("item-1: status=ok"));
        assertTrue(LlmJudgeEvaluators.formatConversation(run).contains("Turn 1 User: Lookup item-1"));

        LlmJudgeEvaluators.JudgeClient passClient =
                prompt -> "```json\n{\"explanation\":\"All rubric rules met.\",\"label\":\"pass\"}\n```";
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
