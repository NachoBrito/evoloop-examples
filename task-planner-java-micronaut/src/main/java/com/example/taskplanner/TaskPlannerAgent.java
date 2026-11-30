package com.example.taskplanner;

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
import java.time.LocalDateTime;
import java.time.format.DateTimeParseException;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;

/**
 * Checkpointer-backed Task Planner agent for Micronaut that uses LangChain4j AiServices.
 */
public class TaskPlannerAgent {

    public static final String DEFAULT_LLM_BASE_URL = "http://localhost:8080/v1";
    public static final String DEFAULT_LLM_MODEL = "local-model";

    // Keep SYSTEM_PROMPT compact (<= 120 words) and refactor rather than append patches.
    public static final String SYSTEM_PROMPT =
            "You are a Task Planner assistant. Follow AGENTS.md strictly. "
                    + "Report only tasks returned by list_tasks or created by create_task, and never invent data. "
                    + "Before calling create_task, confirm that description is present, priority is LOW, MEDIUM, or HIGH, "
                    + "and due_date uses ISO-8601 format (YYYY-MM-DDTHH:MM:SS). "
                    + "If any required field is missing or invalid, ask one clear clarifying question without calling tools. "
                    + "If a tool returns an error, reply briefly and honestly without guessing missing values. "
                    + "Politely decline requests outside task planning.";

    public static final Set<String> DOMAIN_TOOLS = Set.of("list_tasks", "create_task");

    private static final ObjectMapper OBJECT_MAPPER = new ObjectMapper();
    private static final TypeReference<Map<String, Object>> MAP_TYPE = new TypeReference<>() {};

    public interface Assistant {
        @SystemMessage(SYSTEM_PROMPT)
        Result<String> chat(@MemoryId String threadId, @UserMessage String message);
    }

    private final TaskPlannerClient client;
    private final TaskPlannerTools tools;
    private final ConversationMemory memory;
    private final String baseUrl;
    private final String model;
    private final String apiKey;
    private volatile Assistant assistant;

    public TaskPlannerAgent(TaskPlannerClient client) {
        this(client, new ConversationMemory.InMemory(), null, null, null);
    }

    public TaskPlannerAgent(
            TaskPlannerClient client,
            ConversationMemory memory,
            String baseUrl,
            String model,
            String apiKey) {
        this.client = Objects.requireNonNull(client, "client must not be null");
        this.tools = new TaskPlannerTools(this.client);
        this.memory = memory != null ? memory : new ConversationMemory.InMemory();
        this.baseUrl = resolveEnv(baseUrl, "LLM_BASE_URL", DEFAULT_LLM_BASE_URL);
        this.model = resolveEnv(model, "LLM_MODEL", DEFAULT_LLM_MODEL);
        this.apiKey = resolveEnv(apiKey, "LLM_API_KEY", "not-needed");
    }

    public static TaskPlannerAgent create(TaskPlannerClient client) {
        return new TaskPlannerAgent(client);
    }

    public ConversationMemory memory() {
        return memory;
    }

    public TaskPlannerTools tools() {
        return tools;
    }

    public String baseUrl() {
        return baseUrl;
    }

    public String model() {
        return model;
    }

    /**
     * Dispatch a domain tool directly by name for deterministic unit tests.
     */
    public String invokeTool(String toolName, Map<String, Object> args) {
        Map<String, Object> safeArgs = args == null ? Map.of() : args;
        return switch (toolName) {
            case "list_tasks" -> tools.listTasks();
            case "create_task" -> invokeCreateTask(safeArgs);
            default -> "Error: Unknown tool '" + toolName + "'.";
        };
    }

    private String invokeCreateTask(Map<String, Object> args) {
        String description = args.get("description") == null ? null : String.valueOf(args.get("description"));
        String priority = args.get("priority") == null ? null : String.valueOf(args.get("priority"));
        Object rawDueDate = args.get("due_date");
        LocalDateTime dueDate;
        if (rawDueDate == null) {
            dueDate = null;
        } else if (rawDueDate instanceof LocalDateTime dt) {
            dueDate = dt;
        } else {
            try {
                dueDate = LocalDateTime.parse(String.valueOf(rawDueDate).trim());
            } catch (DateTimeParseException exc) {
                return "Error: Invalid due_date '" + rawDueDate + "'. Use ISO-8601 format YYYY-MM-DDTHH:MM:SS.";
            }
        }
        return tools.createTask(description, priority, dueDate);
    }

    public void recordTurn(String threadId, String userInput, String assistantReply) {
        memory.append(threadId, new ConversationMemory.Message("user", userInput));
        memory.append(threadId, new ConversationMemory.Message("assistant", assistantReply));
    }

    /**
     * Run one conversational turn through LangChain4j AiServices and capture tool executions.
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
