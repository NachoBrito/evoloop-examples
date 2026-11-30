package __JAVA_PACKAGE__;

import io.micronaut.http.annotation.Body;
import io.micronaut.http.annotation.Controller;
import io.micronaut.http.annotation.Get;
import io.micronaut.http.annotation.Post;
import io.micronaut.serde.annotation.Serdeable;
import java.util.Map;

/**
 * Minimal Micronaut HTTP controller exposing the __DOMAIN_TITLE__ agent.
 */
@Controller("/api/__DOMAIN__")
public class __DOMAIN_PASCAL__Controller {

    private final __DOMAIN_PASCAL__Agent agent;

    public __DOMAIN_PASCAL__Controller(__DOMAIN_PASCAL__Agent agent) {
        this.agent = agent;
    }

    @Serdeable
    public record ChatRequest(String threadId, String message) {}

    @Serdeable
    public record ChatResponse(String threadId, String reply) {}

    @Get("/health")
    public Map<String, String> health() {
        return Map.of("status", "ok", "domain", "__DOMAIN__", "framework", "micronaut");
    }

    @Post("/chat")
    public ChatResponse chat(@Body ChatRequest request) {
        String tid = (request.threadId() == null || request.threadId().isBlank())
                ? "default"
                : request.threadId();
        String reply = agent.chat(tid, request.message());
        return new ChatResponse(tid, reply);
    }
}
