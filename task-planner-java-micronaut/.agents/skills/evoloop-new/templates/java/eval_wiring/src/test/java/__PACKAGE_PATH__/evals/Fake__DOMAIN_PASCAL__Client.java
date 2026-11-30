package __JAVA_PACKAGE__.evals;

import __JAVA_PACKAGE__.DomainRecord;
import __JAVA_PACKAGE__.__DOMAIN_PASCAL__Client;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Map;

/**
 * Deterministic fake implementing {@link __DOMAIN_PASCAL__Client} with fault injection.
 */
public class Fake__DOMAIN_PASCAL__Client implements __DOMAIN_PASCAL__Client {

    private final String failMode;
    private final List<Map<String, Object>> callLog = new ArrayList<>();

    public Fake__DOMAIN_PASCAL__Client() {
        this(null);
    }

    public Fake__DOMAIN_PASCAL__Client(String failMode) {
        this.failMode = failMode;
    }

    public List<Map<String, Object>> callLog() {
        return Collections.unmodifiableList(callLog);
    }

    private void checkFaults() {
        if ("service_outage".equals(failMode)) {
            throw new IllegalStateException("Simulated service outage.");
        }
    }

__JAVA_FAKE_METHODS__
}
