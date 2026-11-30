package com.example.taskplanner;

import java.util.List;
import java.util.Map;

/**
 * Standardized per-turn result that runtime entrypoints and evaluation adapters share.
 */
public record TurnOutcome(
        String finalResponse,
        List<ToolInvocation> toolCalls,
        boolean skillLoaded) {

    public record ToolInvocation(String name, Map<String, Object> args, String result) {
        public ToolInvocation(String name, Map<String, Object> args) {
            this(name, args, null);
        }
    }
}
