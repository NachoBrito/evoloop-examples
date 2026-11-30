package __JAVA_PACKAGE__;

import java.util.ArrayList;
import java.util.List;
import java.util.Objects;
import java.util.Set;
import java.util.concurrent.CopyOnWriteArrayList;
import org.springframework.ai.chat.client.ChatClient;
import org.springframework.ai.chat.messages.AssistantMessage;
import org.springframework.ai.chat.messages.Message;
import org.springframework.ai.chat.messages.UserMessage;
import org.springframework.ai.openai.OpenAiChatModel;
import org.springframework.ai.openai.OpenAiChatOptions;
import org.springframework.ai.openai.api.OpenAiApi;

/**
 * Checkpointer-backed __DOMAIN_TITLE__ agent powered by Spring AI {@link ChatClient} and {@code @Tool}.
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
    private volatile ChatClient chatClient;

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
     * Execute one conversational turn via Spring AI ChatClient with native tool execution and capture.
     */
    public TurnOutcome runTurn(String threadId, String userInput) {
        List<Message> messages = new ArrayList<>();
        for (ConversationMemory.Message m : memory.getMessages(threadId)) {
            if ("assistant".equals(m.role())) {
                messages.add(new AssistantMessage(m.content()));
            } else {
                messages.add(new UserMessage(m.content()));
            }
        }
        messages.add(new UserMessage(userInput));

        List<TurnOutcome.ToolInvocation> captured = new CopyOnWriteArrayList<>();
        __DOMAIN_PASCAL__Tools turnTools = new __DOMAIN_PASCAL__Tools(client, captured);

        String reply = getOrCreateChatClient()
                .prompt()
                .messages(messages)
                .tools(turnTools)
                .call()
                .content();
        String finalReply = reply != null ? reply.trim() : "";
        recordTurn(threadId, userInput, finalReply);
        return new TurnOutcome(finalReply, List.copyOf(captured), false);
    }

    public String chat(String threadId, String userInput) {
        return runTurn(threadId, userInput).finalResponse();
    }

    private ChatClient getOrCreateChatClient() {
        ChatClient current = this.chatClient;
        if (current != null) {
            return current;
        }
        synchronized (this) {
            if (this.chatClient == null) {
                // Spring AI OpenAiApi appends /v1/chat/completions automatically.
                String springBaseUrl = baseUrl.endsWith("/v1")
                        ? baseUrl.substring(0, baseUrl.length() - 3)
                        : baseUrl;
                OpenAiApi openAiApi = OpenAiApi.builder()
                        .baseUrl(springBaseUrl)
                        .apiKey(apiKey)
                        .build();
                OpenAiChatModel chatModel = OpenAiChatModel.builder()
                        .openAiApi(openAiApi)
                        .defaultOptions(OpenAiChatOptions.builder()
                                .model(model)
                                .temperature(0.0)
                                .build())
                        .build();
                this.chatClient = ChatClient.builder(chatModel)
                        .defaultSystem(SYSTEM_PROMPT)
                        .build();
            }
            return this.chatClient;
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
