package com.example.taskplanner.evals;

import java.util.Map;
import java.util.Set;

/**
 * Framework-agnostic Java adapter interface for running single- or multi-turn agent flows.
 * Implement this for Spring AI, LangChain4j, ADK-Java, or any custom Java agent runtime.
 */
@FunctionalInterface
public interface AgentAdapter {
    FlowRunResult runCase(Map<String, Object> flowCase, Set<String> domainTools);
}
