package __JAVA_PACKAGE__;

/**
 * Immutable value object returned by __DOMAIN_TITLE__ client operations.
 */
public record DomainRecord(String query, String status, String detail) {
    public DomainRecord(String query, String status) {
        this(query, status, "");
    }
}
