package fr.courtois.terrain;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.pdf.PdfDocument;

import java.io.File;
import java.io.FileOutputStream;
import java.util.List;
import java.util.UUID;

/** Convertit une ou deux photos pleine resolution en PDF multipage, en local. */
public final class ControlPDF {
    private ControlPDF() {}

    public static File build(Context context, List<File> photos) throws Exception {
        if (photos.isEmpty() || photos.size() > 2)
            throw new IllegalArgumentException("Un rapport doit contenir 1 ou 2 pages.");
        File directory = new File(context.getFilesDir(), "rapports_en_attente");
        if (!directory.exists() && !directory.mkdirs())
            throw new IllegalStateException("Impossible de creer le dossier des rapports.");
        File output = new File(directory, "rapport-" + UUID.randomUUID() + ".pdf");
        PdfDocument doc = new PdfDocument();
        boolean written = false;
        try {
            for (int i = 0; i < photos.size(); i++) {
                BitmapFactory.Options bounds = new BitmapFactory.Options();
                bounds.inJustDecodeBounds = true;
                BitmapFactory.decodeFile(photos.get(i).getAbsolutePath(), bounds);
                if (bounds.outWidth <= 0 || bounds.outHeight <= 0)
                    throw new IllegalArgumentException("Photo illisible.");
                int sample = 1;
                while (Math.max(bounds.outWidth / sample, bounds.outHeight / sample) > 2800)
                    sample *= 2;
                BitmapFactory.Options opts = new BitmapFactory.Options();
                opts.inSampleSize = sample;
                Bitmap bitmap = BitmapFactory.decodeFile(photos.get(i).getAbsolutePath(), opts);
                if (bitmap == null) throw new IllegalArgumentException("Photo illisible.");
                try {
                    PdfDocument.PageInfo pageInfo = new PdfDocument.PageInfo.Builder(595, 842, i + 1).create();
                    PdfDocument.Page page = doc.startPage(pageInfo);
                    Canvas canvas = page.getCanvas();
                    canvas.drawColor(Color.WHITE);
                    float availableWidth = 555, availableHeight = 802;
                    float ratio = Math.min(availableWidth / bitmap.getWidth(), availableHeight / bitmap.getHeight());
                    float width = bitmap.getWidth() * ratio, height = bitmap.getHeight() * ratio;
                    android.graphics.RectF dest = new android.graphics.RectF(
                            (595 - width) / 2f, (842 - height) / 2f,
                            (595 + width) / 2f, (842 + height) / 2f);
                    Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
                    canvas.drawBitmap(bitmap, null, dest, paint);
                    doc.finishPage(page);
                } finally {
                    bitmap.recycle();
                }
            }
            try (FileOutputStream stream = new FileOutputStream(output)) {
                doc.writeTo(stream);
                written = true;
            }
        } finally {
            doc.close();
            if (!written) output.delete();
        }
        if (output.length() > 15 * 1024 * 1024) {
            output.delete();
            throw new IllegalArgumentException("PDF trop volumineux (> 15 Mo).");
        }
        return output;
    }
}
