package __JAVA_PACKAGE__.evals;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import __JAVA_PACKAGE__.evals.FlowRunResult.DomainToolCall;
import __JAVA_PACKAGE__.evals.FlowRunResult.EvalOutcome;
import __JAVA_PACKAGE__.evals.FlowRunResult.TurnResult;
import java.util.List;
import java.util.Map;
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
}
