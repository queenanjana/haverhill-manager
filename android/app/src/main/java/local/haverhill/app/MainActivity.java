package local.haverhill.app;

import android.Manifest;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import android.webkit.WebView;
import androidx.activity.EdgeToEdge;
import androidx.core.app.ActivityCompat;
import androidx.core.content.ContextCompat;
import com.getcapacitor.BridgeActivity;
import com.getcapacitor.WebViewListener;
import local.haverhill.app.push.Notifier;
import local.haverhill.app.push.PushPrefs;
import local.haverhill.app.push.Registrar;
import org.unifiedpush.android.connector.UnifiedPush;

/**
 * The app (REQ-031): the household server in a WebView. It registers with the phone's UnifiedPush distributor (the
 * ntfy app), tells the server the endpoint once someone signs in, and opens a reminder's page from its
 * notification. When the server cannot be reached, Capacitor shows the local not-connected page.
 */
public class MainActivity extends BridgeActivity {

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        EdgeToEdge.enable(this);
        PushPrefs.setServer(this, getBridge().getServerUrl());
        Notifier.createChannel(this);
        askForNotifications();
        UnifiedPush.tryUseCurrentOrDefaultDistributor(this, success -> {
            if (success) UnifiedPush.register(this, "default", null, null);
            return kotlin.Unit.INSTANCE;
        });
        getBridge().addWebViewListener(new WebViewListener() {
            @Override
            public void onPageLoaded(WebView webView) {
                Registrar.sync(MainActivity.this);
            }
        });
        openFrom(getIntent());
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        openFrom(intent);
    }

    private void askForNotifications() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU) return;
        if (ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED) return;
        ActivityCompat.requestPermissions(this, new String[] { Manifest.permission.POST_NOTIFICATIONS }, 1);
    }

    /** A notification carries the reminder's page; only pages on the household server are opened. */
    private void openFrom(Intent intent) {
        String url = intent == null ? null : intent.getStringExtra(Notifier.EXTRA_URL);
        String server = getBridge().getServerUrl();
        if (url != null && server != null && (url.equals(server) || url.startsWith(server + "/"))) {
            getBridge().getWebView().loadUrl(url);
        }
    }
}
