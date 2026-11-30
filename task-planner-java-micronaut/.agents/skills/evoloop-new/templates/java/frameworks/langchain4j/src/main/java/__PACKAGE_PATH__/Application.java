package __JAVA_PACKAGE__;

import java.util.Scanner;

/**
 * Minimal runnable LangChain4j CLI application for __PROJECT_NAME__.
 *
 * Run single prompt:  mvn exec:java -Dexec.args="--prompt 'Lookup item-1'"
 * Run interactive:    mvn exec:java   (or ./gradlew run)
 */
public class Application {

    public static void main(String[] args) {
        String prompt = null;
        String threadId = "interactive";
        for (int i = 0; i < args.length; i++) {
            if ("--prompt".equals(args[i]) && i + 1 < args.length) {
                prompt = args[++i];
            } else if ("--thread-id".equals(args[i]) && i + 1 < args.length) {
                threadId = args[++i];
            }
        }

        __DOMAIN_PASCAL__Agent agent = __DOMAIN_PASCAL__Agent.create(new Default__DOMAIN_PASCAL__Client());

        if (prompt != null) {
            System.out.println(agent.chat(threadId, prompt));
            return;
        }

        System.out.println("__DOMAIN_TITLE__ LangChain4j agent ready. Type 'exit' to quit.");
        try (Scanner scanner = new Scanner(System.in)) {
            while (true) {
                System.out.print("you> ");
                if (!scanner.hasNextLine()) {
                    break;
                }
                String line = scanner.nextLine().trim();
                if (line.isEmpty() || "exit".equalsIgnoreCase(line) || "quit".equalsIgnoreCase(line)) {
                    break;
                }
                System.out.println("agent> " + agent.chat(threadId, line));
            }
        }
    }
}
