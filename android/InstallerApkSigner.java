import java.io.IOException;
import java.io.OutputStream;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.security.DigestInputStream;
import java.security.MessageDigest;
import java.time.Duration;
import java.util.HexFormat;
import java.util.zip.ZipFile;

final class InstallerApkSigner {
    private static final URI ARCHIVE_URL =
            URI.create("https://dl.google.com/android/repository/build-tools_r35_windows.zip");
    private static final String ARCHIVE_SHA256 =
            "5753c679a1b90bcf6fbc9945a2ce39dfb9e74f1df0831a1e1866ae5b594326f0";
    private static final String SIGNER_SHA256 =
            "00ef9948f843fe395d2440ae3ef41405b8040a6d5d46493bd1902ac0ee6deae7";

    public static void main(String[] args) {
        try {
            install(Path.of(args[0]).toAbsolutePath());
        } catch (Exception error) {
            System.err.println("[ERREUR] Impossible de preparer apksigner : " + error.getMessage());
            System.exit(1);
        }
    }

    private static void install(Path signer) throws Exception {
        if (Files.isRegularFile(signer) && sha256(signer).equals(SIGNER_SHA256)) {
            return;
        }

        Files.createDirectories(signer.getParent());
        Path archive = Files.createTempFile(signer.getParent(), "build-tools-", ".zip");
        try {
            System.out.println("Telechargement d'apksigner depuis Google (environ 60 Mo, une seule fois)...");
            HttpClient client = HttpClient.newBuilder()
                    .connectTimeout(Duration.ofSeconds(20))
                    .followRedirects(HttpClient.Redirect.NORMAL)
                    .build();
            HttpRequest request = HttpRequest.newBuilder(ARCHIVE_URL)
                    .timeout(Duration.ofMinutes(5))
                    .build();
            HttpResponse<Path> response = client.send(request, HttpResponse.BodyHandlers.ofFile(archive));
            if (response.statusCode() != 200 || !sha256(archive).equals(ARCHIVE_SHA256)) {
                throw new IOException("Archive Google invalide (HTTP " + response.statusCode() + ").");
            }
            extractSigner(archive, signer);
        } finally {
            Files.deleteIfExists(archive);
        }
    }

    private static void extractSigner(Path archive, Path signer) throws Exception {
        Path candidate = Files.createTempFile(signer.getParent(), "apksigner-", ".jar");
        try (ZipFile zip = new ZipFile(archive.toFile())) {
            try (var input = zip.getInputStream(zip.getEntry("android-15/lib/apksigner.jar"))) {
                Files.copy(input, candidate, StandardCopyOption.REPLACE_EXISTING);
            }
            if (!sha256(candidate).equals(SIGNER_SHA256)) {
                throw new IOException("L'empreinte d'apksigner ne correspond pas.");
            }
            Files.move(candidate, signer, StandardCopyOption.REPLACE_EXISTING);
        } finally {
            Files.deleteIfExists(candidate);
        }
    }

    private static String sha256(Path file) throws Exception {
        MessageDigest digest = MessageDigest.getInstance("SHA-256");
        try (var input = new DigestInputStream(Files.newInputStream(file), digest)) {
            input.transferTo(OutputStream.nullOutputStream());
        }
        return HexFormat.of().formatHex(digest.digest());
    }
}
