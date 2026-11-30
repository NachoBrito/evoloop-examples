package __JAVA_PACKAGE__.evals;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import __JAVA_PACKAGE__.DomainRecord;
import __JAVA_PACKAGE__.__DOMAIN_PASCAL__Agent;
import __JAVA_PACKAGE__.evals.FlowRunResult.DomainToolCall;
import __JAVA_PACKAGE__.evals.FlowRunResult.EvalOutcome;
import __JAVA_PACKAGE__.evals.FlowRunResult.TurnResult;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;

/**
 * Fast offline JUnit 5 unit tests for the __DOMAIN_TITLE__ agent invariants, fakes, and evaluators.
 */
class EvalFrameworkTest {

    @Test
    void systemPromptRespectsWordBudget() {
        int wordCount = __DOMAIN_PASCAL__Agent.SYSTEM_PROMPT.trim().split("\\s+").length;
        assertTrue(
                wordCount >= 10 && wordCount <= __MAX_SYSTEM_PROMPT_WORDS__,
                "SYSTEM_PROMPT has " + wordCount + " words (budget <= __MAX_SYSTEM_PROMPT_WORDS__)");
    }

    @Test
    void agentConfiguresCheckpointerAndPersistsMultiTurnState() {
        Fake__DOMAIN_PASCAL__Client fake = new Fake__DOMAIN_PASCAL__Client();
        __DOMAIN_PASCAL__Agent agent = __DOMAIN_PASCAL__Agent.create(fake);
        assertNotNull(agent.memory(), "Default ConversationMemory checkpointer must be configured");

        agent.recordTurn("thread-1", "Turn 1 user", "Turn 1 assistant");
        agent.recordTurn("thread-1", "Turn 2 user", "Turn 2 assistant");
        assertEquals(4, agent.memory().getMessages("thread-1").size());
        assertTrue(agent.invokeTool("__PRIMARY_TOOL__", "item-1").contains("item-1"));
    }

    @Test
    void fakeClientSupportsHappyPathAndServiceOutage() {
        Fake__DOMAIN_PASCAL__Client okClient = new Fake__DOMAIN_PASCAL__Client();
        DomainRecord record = okClient.__PRIMARY_TOOL_CAMEL__("item-1");
        assertEquals("item-1", record.query());
        assertEquals("ok", record.status());

        assertThrows(IllegalArgumentException.class, () -> okClient.__PRIMARY_TOOL_CAMEL__("   "));

        Fake__DOMAIN_PASCAL__Client outageClient = new Fake__DOMAIN_PASCAL__Client("service_outage");
        assertThrows(IllegalStateException.class, () -> outageClient.__PRIMARY_TOOL_CAMEL__("item-1"));
    }

    @Test
    void happyPathDeterministicEvaluatorsPass() {
        Map<String, Object> flowCase = Map.of(
                "id", "happy_path_example",
                "expected_tool_calls", List.of(Map.of("name", "__PRIMARY_TOOL__", "args", Map.of("query", "item-1"))),
                "trajectory_match_mode", "unordered",
                "max_tool_calls", 2,
                "grounded_any_of", List.of(List.of("item-1")));

        DomainToolCall call = new DomainToolCall("__PRIMARY_TOOL__", Map.of("query", "item-1"), 0);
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
