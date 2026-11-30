package com.example.taskplanner.evals;

import com.example.taskplanner.evals.FlowRunResult.DomainToolCall;
import com.example.taskplanner.evals.FlowRunResult.EvalOutcome;
import com.example.taskplanner.evals.FlowRunResult.TurnResult;
import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.function.Function;

/**
 * Zero-dependency LLM-as-a-Judge rubric evaluators for Task Planner agentic flows.
 *
 * Calls any OpenAI-compatible Chat Completions endpoint over {@link HttpClient} and parses
 * verdicts with a recursive-descent JSON parser. Works identically across custom, Spring AI,
 * LangChain4j, Micronaut, and brownfield Java repositories.
 */
public final class LlmJudgeEvaluators {

    // TODO(domain): Adjust default fallback URL or model, or set EVAL_JUDGE_BASE_URL and EVAL_JUDGE_MODEL.
    public static final String DEFAULT_JUDGE_BASE_URL = "http://localhost:8080/v1";
    public static final String DEFAULT_JUDGE_MODEL = "local-model";

    // TODO(domain): Customize the judge persona and style guidelines for Task Planner.
    static final String TRAJECTORY_QUALITY_TEMPLATE = """
            You are an expert evaluator of AI Task Planner agents.
            Review the multi-turn conversation and tool-call trajectory below, and judge whether the
            agent followed the required behavior cleanly, efficiently, and honestly.

            Rubric Criteria:
            __RUBRIC_CRITERIA__

            Agent Trajectory (grouped by user turn):
            __TRAJECTORY__

            Did the agent trajectory satisfy the rubric criteria?
            Respond with ONLY a JSON object containing two keys:
            - "label": "pass" if all key requirements were met, or "fail" if any requirement was violated.
            - "explanation": one concise sentence explaining your verdict.
            """;

    static final String RESPONSE_QUALITY_TEMPLATE = """
            You are an expert evaluator grading a Task Planner assistant final response.
            The assistant must follow these style and accuracy guidelines:
            - Clear, helpful, and concise (human-friendly, not raw tool output)
            - Accurate to tool results (never fabricates data)
            - Honest and transparent when a lookup fails, a service errors, or a request is out of scope

            Task Rubric:
            __RUBRIC_CRITERIA__

            Conversation (all turns):
            __CONVERSATION__

            Final Assistant Response:
            __FINAL_RESPONSE__

            Does the final response satisfy these guidelines and the task rubric?
            Respond with ONLY a JSON object containing two keys:
            - "label": "pass" or "fail".
            - "explanation": one concise sentence explaining your verdict.
            """;

    private LlmJudgeEvaluators() {}

    /** Functional interface for LLM judge completions so offline unit tests can inject fakes. */
    @FunctionalInterface
    public interface JudgeClient {
        /** Send one judge prompt and return the raw assistant reply text. */
        String complete(String prompt);
    }

    /** Create the default OpenAI-compatible judge client from environment variables. */
    public static JudgeClient buildDefaultClient() {
        return buildDefaultClient(null, null, null);
    }

    /** Create an OpenAI-compatible judge client with explicit overrides and environment fallbacks. */
    public static JudgeClient buildDefaultClient(String baseUrl, String model, String apiKey) {
        String resolvedBaseUrl = resolveSetting(
                baseUrl, "EVAL_JUDGE_BASE_URL", "LLM_BASE_URL", DEFAULT_JUDGE_BASE_URL);
        String resolvedModel = resolveSetting(
                model, "EVAL_JUDGE_MODEL", "LLM_MODEL", DEFAULT_JUDGE_MODEL);
        String resolvedApiKey = resolveSetting(
                apiKey, "EVAL_JUDGE_API_KEY", "LLM_API_KEY", "not-needed");
        return new OpenAiJudgeClient(resolvedBaseUrl, resolvedModel, resolvedApiKey);
    }

    /** Group trajectory messages and tool calls by 1-based user turn as JSON. */
    public static String formatTrajectory(FlowRunResult run) {
        if (run.turns() == null || run.turns().isEmpty()) {
            Map<String, Object> fallback = new LinkedHashMap<>();
            fallback.put("tool_calls", toToolCallMaps(run.domainToolCalls()));
            fallback.put("final_response", run.finalResponse() == null ? "" : run.finalResponse());
            return toJson(fallback);
        }
        List<Map<String, Object>> structured = new ArrayList<>();
        for (int i = 0; i < run.turns().size(); i++) {
            TurnResult turn = run.turns().get(i);
            Map<String, Object> entry = new LinkedHashMap<>();
            entry.put("turn", i + 1);
            entry.put("user_input", turn.userInput() == null ? "" : turn.userInput());
            entry.put("tool_calls", toToolCallMaps(turn.domainToolCalls()));
            entry.put("assistant_response", turn.finalResponse() == null ? "" : turn.finalResponse());
            structured.add(entry);
        }
        return toJson(structured);
    }

    /** Render the full multi-turn user and assistant conversation for response grading. */
    public static String formatConversation(FlowRunResult run) {
        if (run.turns() == null || run.turns().isEmpty()) {
            return "";
        }
        List<String> lines = new ArrayList<>();
        for (int i = 0; i < run.turns().size(); i++) {
            TurnResult turn = run.turns().get(i);
            int turnNumber = i + 1;
            lines.add("Turn " + turnNumber + " User: " + (turn.userInput() == null ? "" : turn.userInput()));
            lines.add("Turn " + turnNumber + " Assistant: "
                    + (turn.finalResponse() == null ? "" : turn.finalResponse()));
        }
        return String.join("\n", lines);
    }

    /** Grade overall multi-turn trajectory quality with an LLM judge. */
    public static EvalOutcome evaluateTrajectoryQuality(
            FlowRunResult run,
            Map<String, Object> flowCase,
            JudgeClient judgeClient) {
        JudgeClient client = Objects.requireNonNull(judgeClient, "judgeClient must not be null");
        String rubric = resolveRubric(flowCase);
        String prompt = TRAJECTORY_QUALITY_TEMPLATE
                .replace("__RUBRIC_CRITERIA__", rubric)
                .replace("__TRAJECTORY__", formatTrajectory(run));
        return parseVerdict("trajectory_quality", client.complete(prompt));
    }

    /** Grade final response tone, clarity, and accuracy with an LLM judge. */
    public static EvalOutcome evaluateResponseQuality(
            FlowRunResult run,
            Map<String, Object> flowCase,
            JudgeClient judgeClient) {
        if (run.finalResponse() == null || run.finalResponse().isBlank()) {
            return new EvalOutcome("response_quality", false, 0.0, "Final agent response is empty.");
        }
        JudgeClient client = Objects.requireNonNull(judgeClient, "judgeClient must not be null");
        String rubric = resolveRubric(flowCase);
        String prompt = RESPONSE_QUALITY_TEMPLATE
                .replace("__RUBRIC_CRITERIA__", rubric)
                .replace("__CONVERSATION__", formatConversation(run))
                .replace("__FINAL_RESPONSE__", run.finalResponse());
        return parseVerdict("response_quality", client.complete(prompt));
    }

    /** Run all LLM-as-a-Judge rubric evaluators using the default environment configuration. */
    public static List<EvalOutcome> runAll(FlowRunResult run, Map<String, Object> flowCase) {
        return runAll(run, flowCase, buildDefaultClient());
    }

    /** Run all LLM-as-a-Judge rubric evaluators using an explicit {@link JudgeClient}. */
    public static List<EvalOutcome> runAll(
            FlowRunResult run,
            Map<String, Object> flowCase,
            JudgeClient judgeClient) {
        JudgeClient client = Objects.requireNonNull(judgeClient, "judgeClient must not be null");
        return List.of(
                evaluateTrajectoryQuality(run, flowCase, client),
                evaluateResponseQuality(run, flowCase, client));
    }

    static EvalOutcome parseVerdict(String evaluatorName, String rawReply) {
        if (rawReply == null || rawReply.isBlank()) {
            return new EvalOutcome(evaluatorName, false, 0.0, "Judge returned an empty response.");
        }
        String candidate = extractJsonObjectText(stripCodeFences(rawReply.trim()));
        Object parsed;
        try {
            parsed = MiniJson.parse(candidate);
        } catch (IllegalArgumentException exc) {
            return new EvalOutcome(
                    evaluatorName,
                    false,
                    0.0,
                    "Judge returned malformed JSON (" + exc.getMessage() + "): " + truncate(rawReply, 180));
        }
        if (!(parsed instanceof Map<?, ?> map)) {
            return new EvalOutcome(
                    evaluatorName,
                    false,
                    0.0,
                    "Judge response must be a JSON object: " + truncate(rawReply, 180));
        }
        Object labelObj = map.get("label");
        String label = labelObj == null ? "" : String.valueOf(labelObj).trim().toLowerCase(Locale.ROOT);
        Object explanationObj = map.get("explanation");
        String explanation = explanationObj != null && !String.valueOf(explanationObj).isBlank()
                ? String.valueOf(explanationObj).trim()
                : "Judge label: " + label;

        if ("pass".equals(label)) {
            return new EvalOutcome(evaluatorName, true, 1.0, explanation);
        }
        if ("fail".equals(label)) {
            return new EvalOutcome(evaluatorName, false, 0.0, explanation);
        }
        return new EvalOutcome(
                evaluatorName,
                false,
                0.0,
                "Judge returned unexpected label '" + label + "': " + truncate(rawReply, 180));
    }

    private static String resolveRubric(Map<String, Object> flowCase) {
        if (flowCase == null || flowCase.get("rubric_criteria") == null) {
            return "Follow assistant rules.";
        }
        String text = String.valueOf(flowCase.get("rubric_criteria")).trim();
        return text.isEmpty() ? "Follow assistant rules." : text;
    }

    private static List<Map<String, Object>> toToolCallMaps(List<DomainToolCall> calls) {
        if (calls == null || calls.isEmpty()) {
            return List.of();
        }
        List<Map<String, Object>> out = new ArrayList<>();
        for (DomainToolCall tc : calls) {
            Map<String, Object> item = new LinkedHashMap<>();
            item.put("name", tc.name());
            item.put("args", tc.args() == null ? Map.of() : tc.args());
            if (tc.result() != null) {
                item.put("result", tc.result());
            }
            out.add(item);
        }
        return out;
    }

    private static String resolveSetting(
            String explicit,
            String primaryEnv,
            String secondaryEnv,
            String fallback) {
        if (explicit != null && !explicit.isBlank()) {
            return explicit.trim();
        }
        String primary = System.getenv(primaryEnv);
        if (primary != null && !primary.isBlank()) {
            return primary.trim();
        }
        String secondary = System.getenv(secondaryEnv);
        if (secondary != null && !secondary.isBlank()) {
            return secondary.trim();
        }
        return fallback;
    }

    private static String stripCodeFences(String text) {
        if (!text.startsWith("```")) {
            return text;
        }
        int firstNewline = text.indexOf('\n');
        if (firstNewline < 0) {
            return text;
        }
        int closingFence = text.lastIndexOf("```");
        if (closingFence > firstNewline) {
            return text.substring(firstNewline + 1, closingFence).trim();
        }
        return text.substring(firstNewline + 1).trim();
    }

    private static String extractJsonObjectText(String text) {
        if (text.startsWith("{")) {
            return text;
        }
        int start = text.indexOf('{');
        int end = text.lastIndexOf('}');
        if (start >= 0 && end > start) {
            return text.substring(start, end + 1);
        }
        return text;
    }

    private static String truncate(String text, int maxLen) {
        String compact = text.replace('\n', ' ').replace('\r', ' ').trim();
        return compact.length() <= maxLen ? compact : compact.substring(0, maxLen) + "...";
    }

    /** Pure-JDK 17 OpenAI-compatible Chat Completions client for LLM judge calls. */
    public static final class OpenAiJudgeClient implements JudgeClient {

        private final String endpointUrl;
        private final String model;
        private final String apiKey;
        private final Function<String, String> transport;

        public OpenAiJudgeClient(String baseUrl, String model, String apiKey) {
            this(baseUrl, model, apiKey, null);
        }

        public OpenAiJudgeClient(
                String baseUrl,
                String model,
                String apiKey,
                Function<String, String> transport) {
            String normalized = baseUrl == null ? "" : baseUrl.trim();
            while (normalized.endsWith("/")) {
                normalized = normalized.substring(0, normalized.length() - 1);
            }
            this.endpointUrl = normalized.endsWith("/chat/completions")
                    ? normalized
                    : normalized + "/chat/completions";
            this.model = model == null || model.isBlank() ? DEFAULT_JUDGE_MODEL : model.trim();
            this.apiKey = apiKey == null || apiKey.isBlank() ? "not-needed" : apiKey.trim();
            this.transport = transport != null ? transport : this::postHttp;
        }

        @Override
        public String complete(String prompt) {
            String requestBody = "{\"model\":" + jsonString(model)
                    + ",\"temperature\":0"
                    + ",\"messages\":[{\"role\":\"user\",\"content\":" + jsonString(prompt) + "}]}";
            String responseBody = transport.apply(requestBody);
            Object root = MiniJson.parse(responseBody);
            return extractAssistantContent(root);
        }

        private String postHttp(String jsonBody) {
            if (!endpointUrl.startsWith("http://") && !endpointUrl.startsWith("https://")) {
                throw new IllegalArgumentException(
                        "Invalid judge base URL '" + endpointUrl + "' (expected http:// or https:// scheme).");
            }
            HttpClient http = HttpClient.newBuilder()
                    .connectTimeout(Duration.ofSeconds(15))
                    .build();
            HttpRequest req = HttpRequest.newBuilder()
                    .uri(URI.create(endpointUrl))
                    .timeout(Duration.ofSeconds(60))
                    .header("Content-Type", "application/json")
                    .header("Authorization", "Bearer " + apiKey)
                    .POST(HttpRequest.BodyPublishers.ofString(jsonBody))
                    .build();
            try {
                HttpResponse<String> resp = http.send(req, HttpResponse.BodyHandlers.ofString());
                if (resp.statusCode() >= 400) {
                    throw new IllegalStateException(
                            "Judge LLM endpoint returned HTTP " + resp.statusCode() + ": " + resp.body());
                }
                return resp.body();
            } catch (IOException | InterruptedException exc) {
                if (exc instanceof InterruptedException) {
                    Thread.currentThread().interrupt();
                }
                throw new IllegalStateException(
                        "Judge LLM endpoint unreachable at " + endpointUrl + ": " + exc.getMessage(), exc);
            }
        }

        private static String extractAssistantContent(Object rootObj) {
            if (!(rootObj instanceof Map<?, ?> root)) {
                return "";
            }
            Object choicesObj = root.get("choices");
            if (!(choicesObj instanceof List<?> choices) || choices.isEmpty()) {
                return "";
            }
            Object first = choices.get(0);
            if (first instanceof Map<?, ?> choice && choice.get("message") instanceof Map<?, ?> msg) {
                Object content = msg.get("content");
                return content == null ? "" : String.valueOf(content).trim();
            }
            return "";
        }
    }

    static String toJson(Object value) {
        if (value == null) {
            return "null";
        }
        if (value instanceof String s) {
            return jsonString(s);
        }
        if (value instanceof Number || value instanceof Boolean) {
            return String.valueOf(value);
        }
        if (value instanceof Map<?, ?> map) {
            StringBuilder sb = new StringBuilder("{");
            boolean first = true;
            for (Map.Entry<?, ?> entry : map.entrySet()) {
                if (!first) {
                    sb.append(',');
                }
                first = false;
                sb.append(jsonString(String.valueOf(entry.getKey())))
                        .append(':')
                        .append(toJson(entry.getValue()));
            }
            return sb.append('}').toString();
        }
        if (value instanceof List<?> list) {
            StringBuilder sb = new StringBuilder("[");
            for (int i = 0; i < list.size(); i++) {
                if (i > 0) {
                    sb.append(',');
                }
                sb.append(toJson(list.get(i)));
            }
            return sb.append(']').toString();
        }
        return jsonString(String.valueOf(value));
    }

    static String jsonString(String value) {
        if (value == null) {
            return "\"\"";
        }
        StringBuilder sb = new StringBuilder("\"");
        for (int i = 0; i < value.length(); i++) {
            char c = value.charAt(i);
            switch (c) {
                case '"' -> sb.append("\\\"");
                case '\\' -> sb.append("\\\\");
                case '\b' -> sb.append("\\b");
                case '\f' -> sb.append("\\f");
                case '\n' -> sb.append("\\n");
                case '\r' -> sb.append("\\r");
                case '\t' -> sb.append("\\t");
                default -> {
                    if (c < 0x20) {
                        sb.append(String.format("\\u%04x", (int) c));
                    } else {
                        sb.append(c);
                    }
                }
            }
        }
        sb.append('"');
        return sb.toString();
    }

    /**
     * Minimal RFC 8259 recursive-descent JSON parser handling arbitrary key order, nested values, and escapes.
     */
    static final class MiniJson {
        private final String src;
        private int pos;

        private MiniJson(String src) {
            this.src = src == null ? "" : src;
        }

        static Object parse(String text) {
            MiniJson parser = new MiniJson(text);
            Object val = parser.parseValue();
            parser.skipWs();
            if (parser.pos < parser.src.length()) {
                throw new IllegalArgumentException("Unexpected trailing content at position " + parser.pos);
            }
            return val;
        }

        private void skipWs() {
            while (pos < src.length() && Character.isWhitespace(src.charAt(pos))) {
                pos++;
            }
        }

        private Object parseValue() {
            skipWs();
            if (pos >= src.length()) {
                throw new IllegalArgumentException("Unexpected end of JSON");
            }
            return switch (src.charAt(pos)) {
                case '{' -> parseObject();
                case '[' -> parseArray();
                case '"' -> parseString();
                case 't' -> parseLiteral("true", Boolean.TRUE);
                case 'f' -> parseLiteral("false", Boolean.FALSE);
                case 'n' -> parseLiteral("null", null);
                default -> parseNumber();
            };
        }

        private Map<String, Object> parseObject() {
            pos++;
            Map<String, Object> map = new LinkedHashMap<>();
            skipWs();
            if (pos < src.length() && src.charAt(pos) == '}') {
                pos++;
                return map;
            }
            while (pos < src.length()) {
                skipWs();
                String key = parseString();
                skipWs();
                if (pos >= src.length() || src.charAt(pos) != ':') {
                    throw new IllegalArgumentException("Expected ':' at position " + pos);
                }
                pos++;
                Object val = parseValue();
                map.put(key, val);
                skipWs();
                if (pos < src.length() && src.charAt(pos) == ',') {
                    pos++;
                } else if (pos < src.length() && src.charAt(pos) == '}') {
                    pos++;
                    return map;
                } else {
                    throw new IllegalArgumentException("Expected ',' or '}' at position " + pos);
                }
            }
            throw new IllegalArgumentException("Unterminated JSON object");
        }

        private List<Object> parseArray() {
            pos++;
            List<Object> list = new ArrayList<>();
            skipWs();
            if (pos < src.length() && src.charAt(pos) == ']') {
                pos++;
                return list;
            }
            while (pos < src.length()) {
                list.add(parseValue());
                skipWs();
                if (pos < src.length() && src.charAt(pos) == ',') {
                    pos++;
                } else if (pos < src.length() && src.charAt(pos) == ']') {
                    pos++;
                    return list;
                } else {
                    throw new IllegalArgumentException("Expected ',' or ']' at position " + pos);
                }
            }
            throw new IllegalArgumentException("Unterminated JSON array");
        }

        private String parseString() {
            if (src.charAt(pos) != '"') {
                throw new IllegalArgumentException("Expected '\"' at position " + pos);
            }
            pos++;
            StringBuilder sb = new StringBuilder();
            while (pos < src.length()) {
                char c = src.charAt(pos++);
                if (c == '"') {
                    return sb.toString();
                }
                if (c == '\\' && pos < src.length()) {
                    char esc = src.charAt(pos++);
                    switch (esc) {
                        case '"', '\\', '/' -> sb.append(esc);
                        case 'b' -> sb.append('\b');
                        case 'f' -> sb.append('\f');
                        case 'n' -> sb.append('\n');
                        case 'r' -> sb.append('\r');
                        case 't' -> sb.append('\t');
                        case 'u' -> {
                            if (pos + 4 > src.length()) {
                                throw new IllegalArgumentException("Incomplete unicode escape at position " + pos);
                            }
                            String hex = src.substring(pos, pos + 4);
                            sb.append((char) Integer.parseInt(hex, 16));
                            pos += 4;
                        }
                        default -> sb.append(esc);
                    }
                } else {
                    sb.append(c);
                }
            }
            throw new IllegalArgumentException("Unterminated JSON string");
        }

        private Object parseLiteral(String expected, Object value) {
            if (src.startsWith(expected, pos)) {
                pos += expected.length();
                return value;
            }
            throw new IllegalArgumentException("Invalid JSON literal at position " + pos);
        }

        private Number parseNumber() {
            int start = pos;
            while (pos < src.length() && "-0123456789.eE+".indexOf(src.charAt(pos)) >= 0) {
                pos++;
            }
            String numStr = src.substring(start, pos);
            if (numStr.isEmpty()) {
                throw new IllegalArgumentException("Expected number at position " + start);
            }
            try {
                if (numStr.contains(".") || numStr.contains("e") || numStr.contains("E")) {
                    return Double.parseDouble(numStr);
                }
                return Long.parseLong(numStr);
            } catch (NumberFormatException exc) {
                throw new IllegalArgumentException("Invalid JSON number '" + numStr + "'", exc);
            }
        }
    }
}
