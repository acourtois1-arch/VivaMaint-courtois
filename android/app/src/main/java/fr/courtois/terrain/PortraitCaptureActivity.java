package fr.courtois.terrain;

import android.os.Bundle;
import com.journeyapps.barcodescanner.CaptureActivity;

public final class PortraitCaptureActivity extends CaptureActivity {
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        SystemInsets.apply(findViewById(com.journeyapps.barcodescanner.R.id.zxing_barcode_scanner));
    }
}
