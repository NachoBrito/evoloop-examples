package __JAVA_PACKAGE__.evals;

import static org.junit.jupiter.api.Assertions.assertTrue;

import __JAVA_PACKAGE__.evals.FlowRunResult.EvalOutcome;
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.stream.Stream;
import org.junit.jupiter.api.Named;
import org.junit.jupiter.api.condition.EnabledIfSystemProperty;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.Arguments;
import org.junit.jupiter.params.provider.MethodSource;
import org.yaml.snakeyaml.Yaml;

/**
 * End-to-end JUnit 5 agentic flow evaluation suite for __DOMAIN_TITLE__.
 *
 * Run live evaluations:
 *   Maven:  mvn test -Dtest=AgenticFlowEvalTest -DrunLiveAgent=true
 *           mvn test -Dtest=AgenticFlowEvalTest -DrunLiveAgent=true -DrunJudge=true
 *   Gradle: ./gradlew test --tests '*AgenticFlowEvalTest' -DrunLiveAgent=true
 *           ./gradlew test --tests '*AgenticFlowEvalTest' -DrunLiveAgent=true -DrunJudge=true
 */
@EnabledIfSystemProperty(named = "runLiveAgent", matches = "true")
class AgenticFlowEvalTest {

    // TODO(domain): List all domain tool names exposed by your Java agent.
    static final Set<String> DOMAIN_TOOLS = Set.of("example_tool");
    static final Path DATASET_PATH = Path.of("evals/datasets/__DOMAIN___flows.yaml");

    static AgentAdapter createAdapter() {
        // TODO(domain): Wire this to your Spring AI / LangChain4j / ADK-Java agent with a fake client.
        throw new UnsupportedOperationException(
                "Wire AgenticFlowEvalTest.createAdapter() to your project's Java agent factory.");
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
