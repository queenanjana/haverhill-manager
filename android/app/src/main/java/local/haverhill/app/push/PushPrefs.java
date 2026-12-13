package local.haverhill.app.push;

import android.content.Context;
import android.content.SharedPreferences;

/** What the app remembers about UnifiedPush: the server, the current endpoint and what the server last accepted. */
public final class PushPrefs {

    private static final String FILE = "haverhill_push";
    private static final String SERVER = "server_url";
    private static final String ENDPOINT = "endpoint";
    private static final String SENT = "sent";

    private PushPrefs() {}

    private static SharedPreferences prefs(Context context) {
        return context.getSharedPreferences(FILE, Context.MODE_PRIVATE);
    }

    public static void setServer(Context context, String url) {
        prefs(context).edit().putString(SERVER, url).apply();
    }

    public static String server(Context context) {
        return prefs(context).getString(SERVER, null);
    }

    public static void setEndpoint(Context context, String endpoint) {
        prefs(context).edit().putString(ENDPOINT, endpoint).remove(SENT).apply();
    }

    public static String endpoint(Context context) {
        return prefs(context).getString(ENDPOINT, null);
    }

    /** `key` names the endpoint and the session it was registered under. */
    public static boolean alreadySent(Context context, String key) {
        return key.equals(prefs(context).getString(SENT, null));
    }

    public static void markSent(Context context, String key) {
        prefs(context).edit().putString(SENT, key).apply();
    }

    public static void clear(Context context) {
        prefs(context).edit().remove(ENDPOINT).remove(SENT).apply();
    }
}
