package __JAVA_PACKAGE__;

import io.micronaut.context.annotation.Factory;
import io.micronaut.context.annotation.Value;
import jakarta.inject.Singleton;

/**
 * Micronaut DI factory wiring the testable client interface, checkpointer, and LangChain4j agent bean.
 */
@Factory
public class __DOMAIN_PASCAL__Factory {

    @Singleton
    public __DOMAIN_PASCAL__Client domainClient() {
        return new Default__DOMAIN_PASCAL__Client();
    }

    @Singleton
    public ConversationMemory conversationMemory() {
        return new ConversationMemory.InMemory();
    }

    @Singleton
    public __DOMAIN_PASCAL__Agent domainAgent(
            __DOMAIN_PASCAL__Client client,
            ConversationMemory memory,
            @Value("${llm.base-url:`http://localhost:8080/v1`}") String baseUrl,
            @Value("${llm.model:local-model}") String model,
            @Value("${llm.api-key:not-needed}") String apiKey) {
        return new __DOMAIN_PASCAL__Agent(client, memory, baseUrl, model, apiKey);
    }
}
