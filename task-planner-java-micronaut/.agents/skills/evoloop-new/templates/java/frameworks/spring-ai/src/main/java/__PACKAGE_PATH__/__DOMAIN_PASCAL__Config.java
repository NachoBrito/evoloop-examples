package __JAVA_PACKAGE__;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

/**
 * Spring configuration wiring the testable client interface, checkpointer, and Spring AI agent bean.
 */
@Configuration
public class __DOMAIN_PASCAL__Config {

    @Bean
    public __DOMAIN_PASCAL__Client domainClient() {
        return new Default__DOMAIN_PASCAL__Client();
    }

    @Bean
    public ConversationMemory conversationMemory() {
        return new ConversationMemory.InMemory();
    }

    @Bean
    public __DOMAIN_PASCAL__Agent domainAgent(
            __DOMAIN_PASCAL__Client client,
            ConversationMemory memory,
            @Value("${llm.base-url:http://localhost:8080/v1}") String baseUrl,
            @Value("${llm.model:local-model}") String model,
            @Value("${llm.api-key:not-needed}") String apiKey) {
        return new __DOMAIN_PASCAL__Agent(client, memory, baseUrl, model, apiKey);
    }
}
