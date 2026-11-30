package com.example.taskplanner.evals;

import java.util.List;
import java.util.Map;

/** Framework-agnostic evaluation trace records for Task Planner agentic flows. */
public record FlowRunResult(
        String caseId,
        List<TurnResult> turns,
        List<DomainToolCall> domainToolCalls,
        String finalResponse,
        double totalLatencySeconds,
        boolean skillLoaded) {

    public record DomainToolCall(String name, Map<String, Object> args, int turnIndex, String result) {
        public DomainToolCall(String name, Map<String, Object> args, int turnIndex) {
            this(name, args, turnIndex, null);
        }
    }

    public record TurnResult(
            int turnIndex,
            String userInput,
            List<DomainToolCall> domainToolCalls,
            String finalResponse,
            double latencySeconds) {}

    public record EvalOutcome(String name, boolean passed, double score, String reason) {}
}
