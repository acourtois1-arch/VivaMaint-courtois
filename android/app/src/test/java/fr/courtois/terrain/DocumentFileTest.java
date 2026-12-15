package fr.courtois.terrain;

import static org.junit.Assert.*;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

public class DocumentFileTest {
    @Rule public TemporaryFolder cache = new TemporaryFolder();

    @Test
    public void opensCachedControlWithPdfExtensionWithoutDownloadingItAgain() throws Exception {
        File legacy = cache.newFile("courtois_control_42");
        byte[] report = "%PDF-1.4\n".getBytes(StandardCharsets.US_ASCII);
        Files.write(legacy.toPath(), report);
        DocumentFile document = new DocumentFile(cache.getRoot(), "control", 42, "rapport.bin");

        assertTrue(document.isCached());
        document.prepareForOpening();

        assertEquals("courtois_control_42.pdf", document.file.getName());
        assertArrayEquals(report, Files.readAllBytes(document.file.toPath()));
        assertFalse(legacy.exists());
    }

    @Test
    public void ignoresHtmlReceivedInsteadOfPdf() throws Exception {
        File legacy = cache.newFile("courtois_control_42");
        Files.write(legacy.toPath(), "<html>Connexion</html>".getBytes(StandardCharsets.UTF_8));
        DocumentFile document = new DocumentFile(cache.getRoot(), "control", 42, "rapport.pdf");

        assertFalse(document.isCached());
        assertFalse(document.file.exists());
    }

    @Test
    public void keepsAttachmentExtensionWithoutUsingServerPath() {
        DocumentFile document = new DocumentFile(cache.getRoot(), "attachment", 5, "../notice.DOCX");
        assertEquals(new File(cache.getRoot(), "courtois_attachment_5.docx"), document.file);
    }
}
