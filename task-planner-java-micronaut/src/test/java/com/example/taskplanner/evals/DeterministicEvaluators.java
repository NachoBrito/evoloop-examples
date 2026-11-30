package com.example.taskplanner.evals;

import com.example.taskplanner.evals.FlowRunResult.DomainToolCall;
import com.example.taskplanner.evals.FlowRunResult.EvalOutcome;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;

/** Deterministic evaluators matching the Evoloop contract (trajectory_match, tool_policy, efficiency_budget, groundedness). */
public final class DeterministicEvaluators {

    private DeterministicEvaluators() {}

    @SuppressWarnings("unchecked")
    public static EvalOutcome evaluateTrajectoryMatch(FlowRunResult run, Map<String, Object> flowCase) {
        List<Map<String, Object>> expected =
                (List<Map<String, Object>>) flowCase.getOrDefault("expected_tool_calls", List.of());
        String mode = String.valueOf(flowCase.getOrDefault("trajectory_match_mode", "unordered"));

        if (expected.isEmpty()) {
            if ("strict".equals(mode)) {
                boolean passed = run.domainToolCalls().isEmpty();
                return new EvalOutcome(
                        "trajectory_match",
                        passed,
                        passed ? 1.0 : 0.0,
                        passed
                                ? "No domain tool calls made as expected."
                                : "Expected 0 domain tool calls, got: " + run.domainToolCalls());
            }
            return new EvalOutcome(
                    "trajectory_match", true, 1.0, "No mandatory reference tool calls required (mode=" + mode + ").");
        }

        List<String> actualKeys = run.domainToolCalls().stream()
                .map(c -> canonicalKey(c.name(), c.args()))
                .toList();
        List<String> expectedKeys = expected.stream()
                .map(tc -> canonicalKey(
                        String.valueOf(tc.get("name")),
                        (Map<String, Object>) tc.getOrDefault("args", Map.of())))
                .toList();

        boolean passed = switch (mode) {
            case "strict" -> actualKeys.equals(expectedKeys);
            case "unordered" -> actualKeys.size() == expectedKeys.size()
                    && new HashSet<>(actualKeys).equals(new HashSet<>(expectedKeys));
            case "superset" -> new HashSet<>(actualKeys).containsAll(expectedKeys);
            case "subset" -> new HashSet<>(expectedKeys).containsAll(actualKeys);
            default -> false;
        };

        return new EvalOutcome(
                "trajectory_match",
                passed,
                passed ? 1.0 : 0.0,
                passed
                        ? "Trajectory matched (" + mode + ")."
                        : "Trajectory mismatch (" + mode + "). Expected " + expectedKeys + ", got " + actualKeys);
    }

    @SuppressWarnings("unchecked")
    public static EvalOutcome evaluateToolPolicy(FlowRunResult run, Map<String, Object> flowCase) {
        List<String> violations = new ArrayList<>();
        Set<String> overallForbidden = new HashSet<>(
                (List<String>) flowCase.getOrDefault("forbidden_tools", List.of()));
        for (DomainToolCall call : run.domainToolCalls()) {
            if (overallForbidden.contains(call.name())) {
                violations.add("Forbidden tool called: " + call.name());
            }
        }

        List<Map<String, Object>> turnAssertions =
                (List<Map<String, Object>>) flowCase.getOrDefault("turn_assertions", List.of());
        for (Map<String, Object> assertion : turnAssertions) {
            int turnIdx = ((Number) assertion.get("turn_index")).intValue();
            if (turnIdx >= run.turns().size()) {
                violations.add("Turn " + turnIdx + " missing from run.");
                continue;
            }
            List<String> turnTools = run.turns().get(turnIdx).domainToolCalls().stream()
                    .map(DomainToolCall::name)
                    .toList();
            for (String f : (List<String>) assertion.getOrDefault("forbidden_tools", List.of())) {
                if (turnTools.contains(f)) {
                    violations.add("Turn " + turnIdx + " called forbidden tool: " + f);
                }
            }
            for (String req : (List<String>) assertion.getOrDefault("required_tools", List.of())) {
                if (!turnTools.contains(req)) {
                    violations.add("Turn " + turnIdx + " missed required tool: " + req + " (called: " + turnTools + ")");
                }
            }
        }

        boolean passed = violations.isEmpty();
        return new EvalOutcome(
                "tool_policy",
                passed,
                passed ? 1.0 : 0.0,
                passed ? "All tool policy constraints satisfied." : String.join("; ", violations));
    }

    public static EvalOutcome evaluateEfficiencyBudget(FlowRunResult run, Map<String, Object> flowCase) {
        List<String> issues = new ArrayList<>();
        Object maxObj = flowCase.get("max_tool_calls");
        if (maxObj instanceof Number maxCalls && run.domainToolCalls().size() > maxCalls.intValue()) {
            issues.add("Exceeded max_tool_calls (" + run.domainToolCalls().size() + " > " + maxCalls.intValue() + ").");
        }
        boolean allowDup = Boolean.TRUE.equals(flowCase.get("allow_duplicate_calls"));
        if (!allowDup) {
            Set<String> seen = new HashSet<>();
            for (DomainToolCall call : run.domainToolCalls()) {
                String key = call.turnIndex() + ":" + canonicalKey(call.name(), call.args());
                if (!seen.add(key)) {
                    issues.add("Duplicate redundant tool call detected: turn " + call.turnIndex() + " " + call.name());
                }
            }
        }
        boolean passed = issues.isEmpty();
        return new EvalOutcome(
                "efficiency_budget",
                passed,
                passed ? 1.0 : 0.0,
                passed ? "Within budget (" + run.domainToolCalls().size() + " tool calls)." : String.join("; ", issues));
    }

    @SuppressWarnings("unchecked")
    public static EvalOutcome evaluateGroundedness(FlowRunResult run, Map<String, Object> flowCase) {
        String responseLower = run.finalResponse() == null ? "" : run.finalResponse().toLowerCase(Locale.ROOT);
        List<String> issues = new ArrayList<>();
        if (responseLower.isBlank()) {
            issues.add("Final agent response is empty.");
        } else {
            for (List<String> group : (List<List<String>>) flowCase.getOrDefault("grounded_any_of", List.of())) {
                boolean matched = group.stream().anyMatch(tok -> responseLower.contains(tok.toLowerCase(Locale.ROOT)));
                if (!matched) {
                    issues.add("Expected one of " + group + " in final response.");
                }
            }
            for (String forbidden : (List<String>) flowCase.getOrDefault("forbidden_substrings", List.of())) {
                if (responseLower.contains(forbidden.toLowerCase(Locale.ROOT))) {
                    issues.add("Found forbidden substring '" + forbidden + "' in final response.");
                }
            }
        }
        boolean passed = issues.isEmpty();
        return new EvalOutcome(
                "groundedness",
                passed,
                passed ? 1.0 : 0.0,
                passed ? "Final response is grounded in expected tool outputs." : String.join("; ", issues));
    }

    public static List<EvalOutcome> runAll(FlowRunResult run, Map<String, Object> flowCase) {
        return List.of(
                evaluateTrajectoryMatch(run, flowCase),
                evaluateToolPolicy(run, flowCase),
                evaluateEfficiencyBudget(run, flowCase),
                evaluateGroundedness(run, flowCase));
    }

    private static String canonicalKey(String toolName, Map<String, Object> args) {
        TreeMap<String, String> sorted = new TreeMap<>();
        if (args != null) {
            args.forEach((k, v) -> sorted.put(k, String.valueOf(v).trim().toLowerCase(Locale.ROOT)));
        }
        return toolName + sorted;
    }
}
