package __JAVA_PACKAGE__;

import java.util.List;
import java.util.Objects;
import java.util.Set;
import java.util.function.Function;

/**
 * Checkpointer-backed pure-JDK 17 __DOMAIN_TITLE__ agent.
 *
 * External APIs are injected through {@link __DOMAIN_PASCAL__Client} and multi-turn state is
 * managed by {@link ConversationMemory} so live evaluations stay deterministic and testable.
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

    private final __DOMAIN_PASCAL__Client client;
    private final ConversationMemory memory;
    private final String baseUrl;
    private final String model;
    private final String apiKey;
    private final OpenAiCompatibleRunner runner;

    public __DOMAIN_PASCAL__Agent(__DOMAIN_PASCAL__Client client) {
        this(client, new ConversationMemory.InMemory(), null, null, null, null);
    }

    public __DOMAIN_PASCAL__Agent(
            __DOMAIN_PASCAL__Client client,
            ConversationMemory memory,
            String baseUrl,
            String model) {
        this(client, memory, baseUrl, model, null, null);
    }

    public __DOMAIN_PASCAL__Agent(
            __DOMAIN_PASCAL__Client client,
            ConversationMemory memory,
            String baseUrl,
            String model,
            String apiKey,
            Function<String, String> httpTransport) {
        this.client = Objects.requireNonNull(client, "client must not be null");
        this.memory = memory != null ? memory : new ConversationMemory.InMemory();
        this.baseUrl = resolveEnv(baseUrl, "LLM_BASE_URL", DEFAULT_LLM_BASE_URL);
        this.model = resolveEnv(model, "LLM_MODEL", DEFAULT_LLM_MODEL);
        this.apiKey = resolveEnv(apiKey, "LLM_API_KEY", "not-needed");
        this.runner = new OpenAiCompatibleRunner(this.baseUrl, this.model, this.apiKey, httpTransport);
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

    /**
     * Dispatch a domain tool call against the injected client with uniform error handling.
     */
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

    /**
     * Persist a user/assistant turn in the configured checkpointer.
     */
    public void recordTurn(String threadId, String userInput, String assistantReply) {
        memory.append(threadId, new ConversationMemory.Message("user", userInput));
        memory.append(threadId, new ConversationMemory.Message("assistant", assistantReply));
    }

    /**
     * Execute a full conversational turn with automatic tool dispatch and checkpointer persistence.
     */
    public TurnOutcome runTurn(String threadId, String userInput) {
        List<ConversationMemory.Message> history = memory.getMessages(threadId);
        TurnOutcome outcome = runner.executeTurn(SYSTEM_PROMPT, history, userInput, DOMAIN_TOOLS, this::invokeTool);
        recordTurn(threadId, userInput, outcome.finalResponse());
        return outcome;
    }

    /**
     * Convenience wrapper returning only the assistant's final text reply.
     */
    public String chat(String threadId, String userInput) {
        return runTurn(threadId, userInput).finalResponse();
    }

    private static String resolveEnv(String explicit, String envVar, String fallback) {
        if (explicit != null && !explicit.isBlank()) {
            return explicit;
        }
        String fromEnv = System.getenv(envVar);
        return (fromEnv != null && !fromEnv.isBlank()) ? fromEnv : fallback;
    }
}
