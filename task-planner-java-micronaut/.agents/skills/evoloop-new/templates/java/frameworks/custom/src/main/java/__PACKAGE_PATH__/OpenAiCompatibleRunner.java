package __JAVA_PACKAGE__;

import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.function.BiFunction;
import java.util.function.Function;

/**
 * Pure-JDK 17 OpenAI-compatible Chat Completions tool-calling runner backed by an
 * order-independent recursive-descent JSON parser (zero external runtime dependencies).
 */
public class OpenAiCompatibleRunner {

    private static final int MAX_TOOL_ROUNDS = 4;

    private final String baseUrl;
    private final String model;
    private final String apiKey;
    private final Function<String, String> transport;

    public OpenAiCompatibleRunner(String baseUrl, String model, String apiKey) {
        this(baseUrl, model, apiKey, null);
    }

    public OpenAiCompatibleRunner(
            String baseUrl,
            String model,
            String apiKey,
            Function<String, String> transport) {
        this.baseUrl = baseUrl.endsWith("/") ? baseUrl.substring(0, baseUrl.length() - 1) : baseUrl;
        this.model = model;
        this.apiKey = apiKey;
        this.transport = transport != null ? transport : this::postHttp;
    }

    @SuppressWarnings("unchecked")
    public TurnOutcome executeTurn(
            String systemPrompt,
            List<ConversationMemory.Message> history,
            String userInput,
            Set<String> toolNames,
            BiFunction<String, String, String> toolExecutor) {
        List<String> messagesJson = new ArrayList<>();
        messagesJson.add(roleContentJson("system", systemPrompt));
        for (ConversationMemory.Message m : history) {
            messagesJson.add(roleContentJson(m.role(), m.content()));
        }
        messagesJson.add(roleContentJson("user", userInput));

        List<TurnOutcome.ToolInvocation> captured = new ArrayList<>();
        String finalResponse = "";

        for (int round = 0; round <= MAX_TOOL_ROUNDS; round++) {
            String requestBody = buildRequestBody(messagesJson, toolNames);
            String responseBody = transport.apply(requestBody);

            Object rootObj = MiniJson.parse(responseBody);
            Map<String, Object> message = extractFirstChoiceMessage(rootObj);
            List<ParsedToolCall> parsedCalls = extractToolCalls(message);

            if (!parsedCalls.isEmpty()) {
                messagesJson.add(assistantToolCallsJson(parsedCalls));
                for (ParsedToolCall tc : parsedCalls) {
                    Map<String, Object> args = parseArgumentsObject(tc.argumentsRaw());
                    String query = args.containsKey("query") ? String.valueOf(args.get("query")) : "";
                    String result = toolExecutor.apply(tc.name(), query);
                    captured.add(new TurnOutcome.ToolInvocation(tc.name(), args, result));
                    messagesJson.add(
                            "{\"role\":\"tool\",\"tool_call_id\":" + jsonString(tc.id())
                                    + ",\"name\":" + jsonString(tc.name())
                                    + ",\"content\":" + jsonString(result) + "}");
                }
                continue;
            }

            Object contentObj = message.get("content");
            finalResponse = contentObj == null ? "" : String.valueOf(contentObj).trim();
            break;
        }

        return new TurnOutcome(finalResponse, List.copyOf(captured), false);
    }

    private String postHttp(String jsonBody) {
        if (!baseUrl.startsWith("http://") && !baseUrl.startsWith("https://")) {
            throw new IllegalArgumentException(
                    "Invalid LLM base URL '" + baseUrl + "' (expected http:// or https:// scheme).");
        }
        HttpClient http = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(15)).build();
        HttpRequest req = HttpRequest.newBuilder()
                .uri(URI.create(baseUrl + "/chat/completions"))
                .timeout(Duration.ofSeconds(60))
                .header("Content-Type", "application/json")
                .header("Authorization", "Bearer " + apiKey)
                .POST(HttpRequest.BodyPublishers.ofString(jsonBody))
                .build();
        try {
            HttpResponse<String> resp = http.send(req, HttpResponse.BodyHandlers.ofString());
            if (resp.statusCode() >= 400) {
                throw new IllegalStateException(
                        "LLM endpoint returned HTTP " + resp.statusCode() + ": " + resp.body());
            }
            return resp.body();
        } catch (IOException | InterruptedException exc) {
            if (exc instanceof InterruptedException) {
                Thread.currentThread().interrupt();
            }
            throw new IllegalStateException("LLM endpoint unreachable at " + baseUrl + ": " + exc.getMessage(), exc);
        }
    }

    private String buildRequestBody(List<String> messagesJson, Set<String> toolNames) {
        StringBuilder tools = new StringBuilder("[");
        boolean first = true;
        for (String name : toolNames) {
            if (!first) {
                tools.append(',');
            }
            first = false;
            tools.append("{\"type\":\"function\",\"function\":{\"name\":")
                    .append(jsonString(name))
                    .append(",\"description\":")
                    .append(jsonString("Run " + name.replace('_', ' ') + " for a concrete query identifier."))
                    .append(",\"parameters\":{\"type\":\"object\",\"properties\":{\"query\":{\"type\":\"string\"}},\"required\":[\"query\"]}}}");
        }
        tools.append(']');

        return "{\"model\":" + jsonString(model)
                + ",\"temperature\":0"
                + ",\"messages\":[" + String.join(",", messagesJson) + "]"
                + ",\"tools\":" + tools + "}";
    }

    private static String roleContentJson(String role, String content) {
        return "{\"role\":" + jsonString(role) + ",\"content\":" + jsonString(content) + "}";
    }

    private static String assistantToolCallsJson(List<ParsedToolCall> calls) {
        StringBuilder sb = new StringBuilder("{\"role\":\"assistant\",\"content\":\"\",\"tool_calls\":[");
        for (int i = 0; i < calls.size(); i++) {
            if (i > 0) {
                sb.append(',');
            }
            ParsedToolCall tc = calls.get(i);
            String argsStr = tc.argumentsRaw() instanceof String s ? s : toJson(tc.argumentsRaw());
            sb.append("{\"id\":").append(jsonString(tc.id()))
                    .append(",\"type\":\"function\",\"function\":{\"name\":").append(jsonString(tc.name()))
                    .append(",\"arguments\":").append(jsonString(argsStr))
                    .append("}}");
        }
        sb.append("]}");
        return sb.toString();
    }

    private record ParsedToolCall(String id, String name, Object argumentsRaw) {}

    @SuppressWarnings("unchecked")
    private static Map<String, Object> extractFirstChoiceMessage(Object rootObj) {
        if (!(rootObj instanceof Map<?, ?> root)) {
            return Map.of();
        }
        Object choicesObj = root.get("choices");
        if (!(choicesObj instanceof List<?> choices) || choices.isEmpty()) {
            return Map.of();
        }
        Object first = choices.get(0);
        if (first instanceof Map<?, ?> choice && choice.get("message") instanceof Map<?, ?> msg) {
            return (Map<String, Object>) msg;
        }
        return Map.of();
    }

    private static List<ParsedToolCall> extractToolCalls(Map<String, Object> message) {
        Object tcObj = message.get("tool_calls");
        if (!(tcObj instanceof List<?> rawList) || rawList.isEmpty()) {
            return List.of();
        }
        List<ParsedToolCall> result = new ArrayList<>();
        int idx = 0;
        for (Object item : rawList) {
            idx++;
            if (!(item instanceof Map<?, ?> tcMap)) {
                continue;
            }
            Object fnObj = tcMap.get("function");
            if (!(fnObj instanceof Map<?, ?> fnMap)) {
                continue;
            }
            Object nameObj = fnMap.get("name");
            if (nameObj == null) {
                continue;
            }
            String id = tcMap.get("id") != null ? String.valueOf(tcMap.get("id")) : "call_" + idx;
            String name = String.valueOf(nameObj);
            Object argsRaw = fnMap.containsKey("arguments") ? fnMap.get("arguments") : "{}";
            result.add(new ParsedToolCall(id, name, argsRaw));
        }
        return result;
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> parseArgumentsObject(Object rawArgs) {
        if (rawArgs instanceof Map<?, ?> map) {
            Map<String, Object> copy = new LinkedHashMap<>();
            map.forEach((k, v) -> copy.put(String.valueOf(k), v));
            return copy;
        }
        if (rawArgs instanceof String s && !s.isBlank()) {
            try {
                Object parsed = MiniJson.parse(s);
                if (parsed instanceof Map<?, ?> map) {
                    return (Map<String, Object>) map;
                }
            } catch (IllegalArgumentException ignored) {
                return Map.of();
            }
        }
        return Map.of();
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
                sb.append(jsonString(String.valueOf(entry.getKey()))).append(':').append(toJson(entry.getValue()));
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
                case '\n' -> sb.append("\\n");
                case '\r' -> sb.append("\\r");
                case '\t' -> sb.append("\\t");
                default -> sb.append(c);
            }
        }
        sb.append('"');
        return sb.toString();
    }

    /**
     * Minimal RFC 8259 recursive-descent JSON parser (handles arbitrary key order, nested structures, and escapes).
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
            pos++; // '{'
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
            pos++; // '['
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
                            String hex = src.substring(pos, Math.min(pos + 4, src.length()));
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
            if (numStr.contains(".") || numStr.contains("e") || numStr.contains("E")) {
                return Double.parseDouble(numStr);
            }
            return Long.parseLong(numStr);
        }
    }
}
