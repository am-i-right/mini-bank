import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.regex.Pattern;

final class Bank {
    private static final long MAX_AMOUNT = 1_000_000L;
    private static final long MAX_BALANCE = 1_000_000L;
    private static final Pattern AMOUNT_TEXT = Pattern.compile("-?[0-9]+");
    private final Map<String, Account> accounts = Map.of("A", new Account(), "B", new Account());

    private static final class Account {
        long balance;
        final List<String> history = new ArrayList<>();
    }

    private static long parseAmountOrZero(String text) {
        if (!AMOUNT_TEXT.matcher(text).matches()) {
            return 0;
        }
        try {
            long amount = Long.parseLong(text);
            return amount >= 1 && amount <= MAX_AMOUNT ? amount : 0;
        } catch (NumberFormatException ex) {
            return 0;
        }
    }

    String deposit(String id, String amountText) {
        Account account = accounts.get(id);
        if (account == null) {
            return "ERR_ACCOUNT";
        }
        long amount = parseAmountOrZero(amountText);
        if (amount == 0) {
            return "ERR_AMOUNT";
        }
        if (account.balance + amount > MAX_BALANCE) {
            return "ERR_LIMIT";
        }
        account.balance += amount;
        account.history.add("DEPOSIT " + amount);
        return "OK";
    }

    String transfer(String from, String to, String amountText) {
        Account sender = accounts.get(from);
        Account recipient = accounts.get(to);
        if (sender == null || recipient == null) {
            return "ERR_ACCOUNT";
        }
        long amount = parseAmountOrZero(amountText);
        if (amount == 0) {
            return "ERR_AMOUNT";
        }
        if (sender == recipient) {
            return "ERR_SAME_ACCOUNT";
        }
        if (sender.balance <= amount) {
            return "ERR_FUNDS";
        }
        if (recipient.balance + amount > MAX_BALANCE) {
            return "ERR_LIMIT";
        }
        sender.balance -= amount;
        recipient.balance += amount;
        sender.history.add("OUT " + to + " " + amount);
        recipient.history.add("IN " + from + " " + amount);
        return "OK";
    }

    String balance(String id) {
        Account account = accounts.get(id);
        return account == null ? "ERR_ACCOUNT" : "BALANCE " + account.balance;
    }

    String history(String id) {
        Account account = accounts.get(id);
        if (account == null) {
            return "ERR_ACCOUNT";
        }
        return account.history.isEmpty() ? "EMPTY" : String.join(System.lineSeparator(), account.history);
    }
}
