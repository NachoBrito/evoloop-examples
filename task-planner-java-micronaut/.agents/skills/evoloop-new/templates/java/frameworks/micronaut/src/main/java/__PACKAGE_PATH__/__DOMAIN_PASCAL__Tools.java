package __JAVA_PACKAGE__;

import dev.langchain4j.agent.tool.P;
import jakarta.inject.Singleton;

/**
 * Domain tool definitions exposed both as Micronaut MCP tools (at /mcp) and as
 * LangChain4j AiServices tools backed by the injectable {@link __DOMAIN_PASCAL__Client}.
 */
@Singleton
public class __DOMAIN_PASCAL__Tools {

    private final __DOMAIN_PASCAL__Client client;

    public __DOMAIN_PASCAL__Tools(__DOMAIN_PASCAL__Client client) {
        this.client = client;
    }

__JAVA_MICRONAUT_MCP_TOOLS__
}
