import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;

public class Main {
    private static final String FORMAT_ERROR = "ERR_FORMAT";

    public static void main(String[] args) throws IOException {
        Bank bank = new Bank();
        BufferedReader input = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
        String line;
        while ((line = input.readLine()) != null) {
            String reply = execute(bank, line);
            System.out.println(reply);
            if (reply.equals("BYE")) {
                break;
            }
        }
    }

    private static String execute(Bank bank, String line) {
        String trimmed = line.trim();
        if (trimmed.isEmpty()) {
            return FORMAT_ERROR;
        }
        String[] words = trimmed.split("\\s+");
        return switch (words[0]) {
            case "deposit" -> words.length == 3 ? bank.deposit(words[1], words[2]) : FORMAT_ERROR;
            case "transfer" -> words.length == 4
                    ? bank.transfer(words[1], words[2], words[3]) : FORMAT_ERROR;
            case "balance" -> words.length == 2 ? bank.balance(words[1]) : FORMAT_ERROR;
            case "history" -> words.length == 2 ? bank.history(words[1]) : FORMAT_ERROR;
            case "exit" -> words.length == 1 ? "BYE" : FORMAT_ERROR;
            default -> "ERR_COMMAND";
        };
    }
}
