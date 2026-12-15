package fr.courtois.terrain;

import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.util.Locale;

final class DocumentFile {
    private final File legacyFile;
    final File file;
    final String extension;

    DocumentFile(File directory, String kind, int id, String filename) {
        if (id <= 0 || (!"attachment".equals(kind) && !"control".equals(kind))) {
            throw new IllegalArgumentException("Document incorrect");
        }
        String stem = "courtois_" + kind + "_" + id;
        legacyFile = new File(directory, stem);
        extension = "control".equals(kind) ? "pdf" : safeExtension(filename);
        file = extension.isEmpty() ? legacyFile : new File(directory, stem + "." + extension);
    }

    private static String safeExtension(String filename) {
        int dot = filename.lastIndexOf('.');
        if (dot < 0) return "";
        String candidate = filename.substring(dot + 1).toLowerCase(Locale.ROOT);
        return candidate.matches("[a-z0-9]{1,12}") ? candidate : "";
    }

    boolean isPdf() {
        return "pdf".equals(extension);
    }

    boolean isCached() {
        return isReadable(file) || (!file.equals(legacyFile) && isReadable(legacyFile));
    }

    void prepareForOpening() throws IOException {
        if (!isReadable(file) && !file.equals(legacyFile) && isReadable(legacyFile)) {
            Files.move(legacyFile.toPath(), file.toPath(), StandardCopyOption.REPLACE_EXISTING);
        }
        if (!isReadable(file)) throw new IOException("Document à télécharger de nouveau.");
    }

    private boolean isReadable(File candidate) {
        if (!candidate.isFile() || candidate.length() == 0) return false;
        try {
            return !isPdf() || hasPdfHeader(candidate);
        } catch (IOException ignored) {
            return false;
        }
    }

    static boolean hasPdfHeader(File file) throws IOException {
        try (InputStream input = Files.newInputStream(file.toPath())) {
            return input.read() == '%' && input.read() == 'P' && input.read() == 'D'
                    && input.read() == 'F' && input.read() == '-';
        }
    }
}
