package __JAVA_PACKAGE__;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import dev.langchain4j.memory.chat.MessageWindowChatMemory;
import dev.langchain4j.model.chat.ChatModel;
import dev.langchain4j.model.openai.OpenAiChatModel;
import dev.langchain4j.service.AiServices;
import dev.langchain4j.service.MemoryId;
import dev.langchain4j.service.Result;
import dev.langchain4j.service.SystemMessage;
import dev.langchain4j.service.UserMessage;
import dev.langchain4j.service.tool.ToolExecution;
import java.time.Duration;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;

/**
 * Checkpointer-backed __DOMAIN_TITLE__ agent for Micronaut powered by LangChain4j {@link AiServices}
 * and {@link __DOMAIN_PASCAL__Tools} (also exposed over Micronaut MCP at /mcp).
 */
public class __DOMAIN_PASCAL__Agent {

    public static final String DEFAULT_LLM_BASE_URL = "http://localhost:8080/v1";
    public static final String DEFAULT_LLM_MODEL = "local-model";

    // Keep SYSTEM_PROMPT compact (<= 120 words) and refactor rather than append patches.
    public static final String SYSTEM_PROMPT =
            "You are a helpful __DOMAIN_TITLE__ assistant. Follow AGENTS.md strictly. "
                    + "Ground every factual statement in domain tool outputs and never fabricate data. "
                    + "If a request is vague or missing required identifiers, ask one clear clarifying question without calling tools. "
                    + "If a tool returns an error, reply briefly and honestly without guessing missing values. "
                    + "Politely decline requests outside the __DOMAIN__ domain.";

    public static final Set<String> DOMAIN_TOOLS = __JAVA_DOMAIN_TOOLS_SET__;

    private static final ObjectMapper OBJECT_MAPPER = new ObjectMapper();
    private static final TypeReference<Map<String, Object>> MAP_TYPE = new TypeReference<>() {};

    public interface Assistant {
        @SystemMessage(SYSTEM_PROMPT)
        Result<String> chat(@MemoryId String threadId, @UserMessage String message);
    }

    private final __DOMAIN_PASCAL__Client client;
    private final __DOMAIN_PASCAL__Tools tools;
    private final ConversationMemory memory;
    private final String baseUrl;
    private final String model;
    private final String apiKey;
    private volatile Assistant assistant;

    public __DOMAIN_PASCAL__Agent(__DOMAIN_PASCAL__Client client) {
        this(client, new ConversationMemory.InMemory(), null, null, null);
    }

    public __DOMAIN_PASCAL__Agent(
            __DOMAIN_PASCAL__Client client,
            ConversationMemory memory,
            String baseUrl,
            String model,
            String apiKey) {
        this.client = Objects.requireNonNull(client, "client must not be null");
        this.tools = new __DOMAIN_PASCAL__Tools(this.client);
        this.memory = memory != null ? memory : new ConversationMemory.InMemory();
        this.baseUrl = resolveEnv(baseUrl, "LLM_BASE_URL", DEFAULT_LLM_BASE_URL);
        this.model = resolveEnv(model, "LLM_MODEL", DEFAULT_LLM_MODEL);
        this.apiKey = resolveEnv(apiKey, "LLM_API_KEY", "not-needed");
    }

    public static __DOMAIN_PASCAL__Agent create(__DOMAIN_PASCAL__Client client) {
        return new __DOMAIN_PASCAL__Agent(client);
    }

    public ConversationMemory memory() {
        return memory;
    }

    public String baseUrl() {
        return baseUrl;
    }

    public String model() {
        return model;
    }

    public String invokeTool(String toolName, String query) {
        try {
            return switch (toolName) {
__JAVA_TOOL_DISPATCH__
                default -> "Error: Unknown tool '" + toolName + "'.";
            };
        } catch (RuntimeException exc) {
            return "Error: " + exc.getMessage();
        }
    }

    public void recordTurn(String threadId, String userInput, String assistantReply) {
        memory.append(threadId, new ConversationMemory.Message("user", userInput));
        memory.append(threadId, new ConversationMemory.Message("assistant", assistantReply));
    }

    /**
     * Execute one conversational turn via LangChain4j AiServices, capturing structured tool executions.
     */
    public TurnOutcome runTurn(String threadId, String userInput) {
        Result<String> result = getOrCreateAssistant().chat(threadId, userInput);
        String finalReply = result.content() != null ? result.content().trim() : "";
        List<TurnOutcome.ToolInvocation> calls = (result.toolExecutions() == null ? List.<ToolExecution>of() : result.toolExecutions())
                .stream()
                .map(exec -> new TurnOutcome.ToolInvocation(
                        exec.request().name(),
                        parseArgs(exec.request().arguments()),
                        exec.result()))
                .toList();
        recordTurn(threadId, userInput, finalReply);
        return new TurnOutcome(finalReply, calls, false);
    }

    public String chat(String threadId, String userInput) {
        return runTurn(threadId, userInput).finalResponse();
    }

    private Assistant getOrCreateAssistant() {
        Assistant current = this.assistant;
        if (current != null) {
            return current;
        }
        synchronized (this) {
            if (this.assistant == null) {
                ChatModel chatModel = OpenAiChatModel.builder()
                        .baseUrl(baseUrl)
                        .modelName(model)
                        .apiKey(apiKey)
                        .temperature(0.0)
                        .timeout(Duration.ofSeconds(60))
                        .build();
                this.assistant = AiServices.builder(Assistant.class)
                        .chatModel(chatModel)
                        .chatMemoryProvider(id -> MessageWindowChatMemory.withMaxMessages(20))
                        .tools(tools)
                        .build();
            }
            return this.assistant;
        }
    }

    private static Map<String, Object> parseArgs(String rawJson) {
        if (rawJson == null || rawJson.isBlank()) {
            return Map.of();
        }
        try {
            return OBJECT_MAPPER.readValue(rawJson, MAP_TYPE);
        } catch (Exception exc) {
            return Map.of();
        }
    }

    private static String resolveEnv(String explicit, String envVar, String fallback) {
        if (explicit != null && !explicit.isBlank()) {
            return explicit;
        }
        String fromEnv = System.getenv(envVar);
        return (fromEnv != null && !fromEnv.isBlank()) ? fromEnv : fallback;
    }
}
