package __JAVA_PACKAGE__;

import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * Minimal Spring Web REST controller exposing the __DOMAIN_TITLE__ agent.
 */
@RestController
@RequestMapping("/api/__DOMAIN__")
public class __DOMAIN_PASCAL__Controller {

    private final __DOMAIN_PASCAL__Agent agent;

    public __DOMAIN_PASCAL__Controller(__DOMAIN_PASCAL__Agent agent) {
        this.agent = agent;
    }

    public record ChatRequest(String threadId, String message) {}

    public record ChatResponse(String threadId, String reply) {}

    @GetMapping("/health")
    public Map<String, String> health() {
        return Map.of("status", "ok", "domain", "__DOMAIN__", "framework", "spring-ai");
    }

    @PostMapping("/chat")
    public ChatResponse chat(@RequestBody ChatRequest request) {
        String tid = (request.threadId() == null || request.threadId().isBlank())
                ? "default"
                : request.threadId();
        String reply = agent.chat(tid, request.message());
        return new ChatResponse(tid, reply);
    }
}
