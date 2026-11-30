package __JAVA_PACKAGE__;

import dev.langchain4j.agent.tool.P;
import dev.langchain4j.agent.tool.Tool;

/**
 * LangChain4j @Tool adapter delegating directly to the injectable {@link __DOMAIN_PASCAL__Client}.
 */
public class __DOMAIN_PASCAL__Tools {

    private final __DOMAIN_PASCAL__Client client;

    public __DOMAIN_PASCAL__Tools(__DOMAIN_PASCAL__Client client) {
        this.client = client;
    }

__JAVA_LANGCHAIN4J_TOOLS__
}
