package __JAVA_PACKAGE__;

import java.util.List;
import java.util.Map;

/**
 * Standardized per-turn execution result shared by runtime entrypoints and evaluation adapters.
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
