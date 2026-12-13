package local.haverhill.app.push;

import android.content.Context;
import android.util.Log;
import android.webkit.CookieManager;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import org.json.JSONObject;

/**
 * Tells the server where to send this phone's reminders (REQ-031): POST /v1/me/ntfy-subscriptions with the
 * UnifiedPush endpoint, using the WebView's own sign-in (session cookie and CSRF token). Runs whenever a page
 * finishes loading or the endpoint changes, and only sends once per endpoint and session.
 */
public final class Registrar {

    private static final String TAG = "HaverhillPush";
    private static final String SESSION_COOKIE = "hvh_session";
    private static final ExecutorService WORKER = Executors.newSingleThreadExecutor();

    private Registrar() {}

    static String cookie(String cookies, String name) {
        if (cookies == null) return null;
        for (String part : cookies.split(";")) {
            String[] pair = part.trim().split("=", 2);
            if (pair.length == 2 && pair[0].equals(name)) return pair[1];
        }
        return null;
    }

    public static void sync(Context context) {
        Context app = context.getApplicationContext();
        String server = PushPrefs.server(app);
        String endpoint = PushPrefs.endpoint(app);
        if (server == null || endpoint == null) return;
        String cookies = CookieManager.getInstance().getCookie(server);
        String session = cookie(cookies, SESSION_COOKIE);
        String csrf = cookie(cookies, "csrftoken");
        if (session == null || csrf == null) return; // not signed in yet
        String key = endpoint + "|" + Integer.toHexString(session.hashCode());
        if (PushPrefs.alreadySent(app, key)) return;
        WORKER.execute(() -> send(app, server, endpoint, cookies, csrf, key));
    }

    private static void send(Context app, String server, String endpoint, String cookies, String csrf, String key) {
        HttpURLConnection connection = null;
        try {
            byte[] body = new JSONObject().put("platform", "unifiedpush").put("endpoint", endpoint).toString().getBytes(StandardCharsets.UTF_8);
            connection = (HttpURLConnection) new URL(server + "/v1/me/ntfy-subscriptions").openConnection();
            connection.setConnectTimeout(5000);
            connection.setReadTimeout(10000);
            connection.setRequestMethod("POST");
            connection.setDoOutput(true);
            connection.setRequestProperty("Content-Type", "application/json");
            connection.setRequestProperty("Accept", "application/json");
            connection.setRequestProperty("Cookie", cookies);
            connection.setRequestProperty("X-CSRFToken", csrf);
            connection.setRequestProperty("Origin", server);
            connection.setRequestProperty("Referer", server + "/");
            try (OutputStream out = connection.getOutputStream()) {
                out.write(body);
            }
            int status = connection.getResponseCode();
            if (status == 200 || status == 201) {
                PushPrefs.markSent(app, key);
                Log.i(TAG, "Registered for reminders");
            } else {
                Log.w(TAG, "The server refused the push registration: HTTP " + status);
            }
        } catch (Exception e) {
            Log.w(TAG, "Push registration failed: " + e.getMessage());
        } finally {
            if (connection != null) connection.disconnect();
        }
    }
}
