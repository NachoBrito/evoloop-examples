package __JAVA_PACKAGE__;

import java.util.List;
import java.util.Map;
import org.springframework.ai.tool.annotation.Tool;
import org.springframework.ai.tool.annotation.ToolParam;

/**
 * Spring AI @Tool adapter backed by {@link __DOMAIN_PASCAL__Client} that records
 * structured tool invocations for deterministic evaluation.
 */
public class __DOMAIN_PASCAL__Tools {

    private final __DOMAIN_PASCAL__Client client;
    private final List<TurnOutcome.ToolInvocation> recorder;

    public __DOMAIN_PASCAL__Tools(
            __DOMAIN_PASCAL__Client client,
            List<TurnOutcome.ToolInvocation> recorder) {
        this.client = client;
        this.recorder = recorder;
    }

__JAVA_SPRING_AI_TOOLS__
}
