package com.example.taskplanner.evals;

import static org.junit.jupiter.api.Assertions.assertTrue;

import com.example.taskplanner.TurnOutcome;
import com.example.taskplanner.TaskPlannerAgent;
import com.example.taskplanner.evals.FlowRunResult.DomainToolCall;
import com.example.taskplanner.evals.FlowRunResult.EvalOutcome;
import com.example.taskplanner.evals.FlowRunResult.TurnResult;
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.stream.Stream;
import org.junit.jupiter.api.Named;
import org.junit.jupiter.api.condition.EnabledIfSystemProperty;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.Arguments;
import org.junit.jupiter.params.provider.MethodSource;
import org.yaml.snakeyaml.Yaml;

/**
 * End-to-end JUnit 5 agentic flow evaluation suite for Task Planner.
 *
 * Run live evaluations:
 *   Maven:  mvn test -Dtest=AgenticFlowEvalTest -DrunLiveAgent=true
 *           mvn test -Dtest=AgenticFlowEvalTest -DrunLiveAgent=true -DrunJudge=true
 *   Gradle: ./gradlew test --tests '*AgenticFlowEvalTest' -DrunLiveAgent=true
 *           ./gradlew test --tests '*AgenticFlowEvalTest' -DrunLiveAgent=true -DrunJudge=true
 */
@EnabledIfSystemProperty(named = "runLiveAgent", matches = "true")
class AgenticFlowEvalTest {

    static final Set<String> DOMAIN_TOOLS = TaskPlannerAgent.DOMAIN_TOOLS;
    static final Path DATASET_PATH = Path.of("evals/datasets/task_planner_flows.yaml");

    @SuppressWarnings("unchecked")
    static FakeTaskPlannerClient buildFakeClient(Map<String, Object> flowCase) {
        Map<String, Object> cfg = (Map<String, Object>) flowCase.get("fake_client");
        String failMode = cfg != null && cfg.get("fail_mode") != null ? String.valueOf(cfg.get("fail_mode")) : null;
        boolean emptyTasks = cfg != null && Boolean.TRUE.equals(cfg.get("empty_tasks"));
        return emptyTasks ? new FakeTaskPlannerClient(failMode, List.of()) : new FakeTaskPlannerClient(failMode);
    }

    @SuppressWarnings("unchecked")
    static AgentAdapter createAdapter() {
        return (flowCase, domainTools) -> {
            FakeTaskPlannerClient fakeClient = buildFakeClient(flowCase);
            TaskPlannerAgent agent = TaskPlannerAgent.create(fakeClient);
            String caseId = String.valueOf(flowCase.getOrDefault("id", "unknown"));
            String threadId = "eval-" + caseId + "-" + UUID.randomUUID().toString().substring(0, 8);

            List<String> turnInputs = (List<String>) flowCase.getOrDefault("turns", List.of());
            List<TurnResult> turns = new ArrayList<>();
            List<DomainToolCall> allCalls = new ArrayList<>();
            double totalLatency = 0.0;
            boolean skillLoaded = false;

            for (int i = 0; i < turnInputs.size(); i++) {
                String userInput = turnInputs.get(i);
                long t0 = System.nanoTime();
                TurnOutcome outcome = agent.runTurn(threadId, userInput);
                double latencySec = (System.nanoTime() - t0) / 1_000_000_000.0;
                totalLatency += latencySec;
                skillLoaded = skillLoaded || outcome.skillLoaded();

                int turnIndex = i;
                List<DomainToolCall> turnCalls = outcome.toolCalls().stream()
                        .filter(tc -> domainTools.contains(tc.name()))
                        .map(tc -> new DomainToolCall(tc.name(), tc.args(), turnIndex, tc.result()))
                        .toList();
                allCalls.addAll(turnCalls);
                turns.add(new TurnResult(turnIndex, userInput, turnCalls, outcome.finalResponse(), latencySec));
            }

            String finalResp = turns.isEmpty() ? "" : turns.get(turns.size() - 1).finalResponse();
            return new FlowRunResult(caseId, turns, allCalls, finalResp, totalLatency, skillLoaded);
        };
    }

    @SuppressWarnings("unchecked")
    static Stream<Arguments> flowCases() throws Exception {
        Yaml yaml = new Yaml();
        try (InputStream in = Files.newInputStream(DATASET_PATH)) {
            Map<String, Object> root = yaml.load(in);
            List<Map<String, Object>> cases = (List<Map<String, Object>>) root.get("cases");
            return cases.stream()
                    .map(c -> Arguments.of(Named.of(String.valueOf(c.get("id")), c)));
        }
    }

    @ParameterizedTest(name = "{0}")
    @MethodSource("flowCases")
    void testAgenticFlow(Map<String, Object> flowCase) {
        FlowRunResult run = createAdapter().runCase(flowCase, DOMAIN_TOOLS);
        List<EvalOutcome> outcomes = new ArrayList<>(DeterministicEvaluators.runAll(run, flowCase));
        if (Boolean.parseBoolean(System.getProperty("runJudge", "false"))) {
            System.out.println("[evoloop] runJudge=true");
            outcomes.addAll(LlmJudgeEvaluators.runAll(run, flowCase));
        }

        // Standardized assertion format parsed by parse_junit_report.py into parsed.json (v1.0)
        List<String> failures = outcomes.stream()
                .filter(o -> !o.passed())
                .map(o -> "  - [" + o.name() + "] " + o.reason())
                .toList();

        assertTrue(
                failures.isEmpty(),
                () -> "Flow '" + flowCase.get("id") + "' failed " + failures.size() + " check(s):\n"
                        + String.join("\n", failures)
                        + "\nFinal response: " + run.finalResponse()
                        + "\nDomain tool calls: " + run.domainToolCalls()
                        + "\nSkill loaded (SKILL.md): " + run.skillLoaded());
    }
}
