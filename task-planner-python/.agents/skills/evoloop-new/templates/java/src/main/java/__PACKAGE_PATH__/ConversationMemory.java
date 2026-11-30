package __JAVA_PACKAGE__;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Thread-scoped checkpointer / conversation state store for deterministic multi-turn flows.
 */
public interface ConversationMemory {

    record Message(String role, String content) {}

    List<Message> getMessages(String threadId);

    void append(String threadId, Message message);

    /**
     * Default in-memory checkpointer enabled by __DOMAIN_PASCAL__Agent.
     */
    class InMemory implements ConversationMemory {
        private final Map<String, List<Message>> threads = new ConcurrentHashMap<>();

        @Override
        public List<Message> getMessages(String threadId) {
            List<Message> existing = threads.get(threadId);
            return existing == null ? List.of() : List.copyOf(existing);
        }

        @Override
        public void append(String threadId, Message message) {
            threads.computeIfAbsent(threadId, k -> new ArrayList<>()).add(message);
        }
    }
}
