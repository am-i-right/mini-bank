import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.time.ZonedDateTime;
import java.time.ZoneId;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Comparator;
import java.util.HexFormat;
import java.util.List;
import java.util.concurrent.TimeUnit;
import java.util.regex.Pattern;

/** Из корня проекта: java tests/Verify.java [sources evidence [T01 T02 ...]] */
class Verify {
    static final Path INPUT = Path.of("tests", "inputs");
    static final Path EXPECTED = Path.of("tests", "expected");
    static final Path JDK = Path.of(System.getProperty("java.home"), "bin");

    static List<String> command(String tool, List<String> arguments) {
        String suffix = System.getProperty("os.name").startsWith("Windows") ? ".exe" : "";
        List<String> result = new ArrayList<>();
        result.add(JDK.resolve(tool + suffix).toString());
        result.addAll(arguments);
        return result;
    }

    static int run(List<String> cmd, Path in, Path out, Path err) throws Exception {
        ProcessBuilder builder = new ProcessBuilder(cmd);
        if (in != null) {
            builder.redirectInput(in.toFile());
        }
        Process process = builder.redirectOutput(out.toFile()).redirectError(err.toFile()).start();
        process.getOutputStream().close();
        if (!process.waitFor(30, TimeUnit.SECONDS)) {
            process.destroyForcibly().waitFor();
            return 124;
        }
        return process.exitValue();
    }

    static String read(Path file) throws Exception {
        return Files.readString(file, StandardCharsets.UTF_8).replace("\r\n", "\n");
    }

    static String sha(Path source) throws Exception {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(source)));
    }

    static List<Path> javaFiles(Path folder) throws Exception {
        try (var files = Files.list(folder)) {
            return files.filter(p -> p.toString().endsWith(".java")).sorted().toList();
        }
    }

    static boolean technical(Path sources, Path classes, Path report) throws Exception {
        List<Path> files = javaFiles(sources);
        List<String> options = new ArrayList<>(List.of("--release", "17", "-encoding", "UTF-8", "-d", classes.toString()));
        options.addAll(files.stream().map(Path::toString).toList());
        int compiled = run(command("javac", options), null, report.resolve("compile.stdout.txt"), report.resolve("compile.stderr.txt"));
        int compiler = run(command("javac", List.of("-version")), null, report.resolve("javac.txt"), report.resolve("javac.stderr.txt"));
        boolean jdk17 = Runtime.version().feature() == 17 && compiler == 0 && read(report.resolve("javac.txt")).startsWith("javac 17");
        String v01 = "java " + Runtime.version() + "\njavac " + String.join(" ", options)
                + "\ncompile exit " + compiled + "\ncompiler " + read(report.resolve("javac.txt")).strip()
                + "\nlaunch java -cp " + classes + " Main\n";
        Files.writeString(report.resolve("V01.txt"), v01);
        if (compiled != 0 || !jdk17) {
            System.err.println(v01 + read(report.resolve("compile.stderr.txt")));
            return false;
        }
        int jdeps = run(command("jdeps", List.of("--print-module-deps", classes.toString())), null,
                report.resolve("jdeps.stdout.txt"), report.resolve("jdeps.stderr.txt"));
        int total = 0;
        List<String> lines = new ArrayList<>();
        List<String> hashes = new ArrayList<>();
        for (Path file : files) {
            // В исходниках приложения используются только обычные строки и однострочные комментарии.
            String code = Pattern.compile("/\\*.*?\\*/", Pattern.DOTALL).matcher(read(file)).replaceAll("");
            int count = (int) code.lines().map(String::strip).filter(s -> !s.isEmpty() && !s.startsWith("//")).count();
            total += count;
            lines.add(file + "\t" + count);
            hashes.add(sha(file) + "  " + file);
        }
        String modules = read(report.resolve("jdeps.stdout.txt")).strip();
        lines.add("total\t" + total);
        lines.add("jdeps --print-module-deps " + classes + "\t" + modules + "\texit " + jdeps);
        Files.write(report.resolve("V02.txt"), lines);
        Files.write(report.resolve("sources.sha256"), hashes);
        return total >= 50 && total <= 150 && jdeps == 0 && modules.equals("java.base");
    }

    static boolean test(String id, String label, Path classes, Path report, List<String> summary) throws Exception {
        Path input = INPUT.resolve(id + ".txt");
        Path expected = EXPECTED.resolve(id + ".txt");
        Path out = report.resolve(label + ".stdout.txt");
        Path err = report.resolve(label + ".stderr.txt");
        int exit = run(command("java", List.of("-cp", classes.toString(), "Main")), input, out, err);
        boolean pass = exit == 0 && Files.size(err) == 0 && read(expected).equals(read(out));
        String status = pass ? "PASS" : "FAIL";
        summary.add(String.join("\t", label, status, Integer.toString(exit), input.toString(), expected.toString(),
                out.getFileName().toString(), err.getFileName().toString()));
        System.out.println(label + " " + status);
        return pass;
    }

    public static void main(String[] args) throws Exception {
        Files.createDirectories(Path.of("out"));
        Path sources = args.length >= 1 ? Path.of(args[0]) : Path.of("src");
        Path report = args.length >= 2 ? Path.of(args[1]) : Files.createTempDirectory(Path.of("out"), "check-");
        Files.createDirectories(report);
        try (var entries = Files.list(report)) {
            if (entries.findAny().isPresent()) {
                throw new IllegalArgumentException("Для нового прогона укажите пустую папку: " + report);
            }
        }
        Path classes = Files.createTempDirectory(Path.of("out"), "classes-");
        List<String> ids;
        try (var names = Files.list(INPUT)) {
            ids = names.map(p -> p.getFileName().toString()).filter(n -> n.matches("T[0-9]{2}\\.txt"))
                    .sorted(Comparator.naturalOrder()).map(n -> n.substring(0, 3)).toList();
        }
        List<String> selected = args.length > 2 ? Arrays.asList(args).subList(2, args.length) : ids;
        if (selected.isEmpty() || !ids.containsAll(selected) || selected.stream().distinct().count() != selected.size()) {
            throw new IllegalArgumentException("Проверьте список сценариев: " + selected);
        }
        Files.writeString(report.resolve("run.txt"), "time " + ZonedDateTime.now(ZoneId.of("Europe/Moscow"))
                + "\nsource " + sources + "\ncases " + String.join(" ", selected) + "\n");
        System.out.println("Evidence " + report);
        if (!technical(sources, classes, report)) {
            System.exit(1);
        }
        List<String> summary = new ArrayList<>(List.of("case\tstatus\texit\tinput\texpected\tstdout\tstderr"));
        boolean ok = true;
        for (String id : selected) {
            ok &= test(id, id, classes, report, summary);
        }
        if (selected.equals(ids) && ids.contains("T17") && ids.contains("T01")) {
            ok &= test("T01", "T01-restart", classes, report, summary);
        }
        Files.write(report.resolve("summary.tsv"), summary);
        System.out.println("V01 PASS, V02 PASS");
        System.exit(ok ? 0 : 1);
    }
}
