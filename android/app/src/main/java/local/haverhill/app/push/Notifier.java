package local.haverhill.app.push;

import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import androidx.core.app.NotificationCompat;
import androidx.core.app.NotificationManagerCompat;
import java.nio.charset.StandardCharsets;
import local.haverhill.app.MainActivity;
import local.haverhill.app.R;
import org.json.JSONObject;

/** Shows a reminder as an Android notification; tapping it opens the reminder in the app (REQ-031). */
public final class Notifier {

    public static final String CHANNEL = "reminders";
    public static final String EXTRA_URL = "local.haverhill.app.URL";

    private Notifier() {}

    public static void createChannel(Context context) {
        NotificationChannel channel = new NotificationChannel(CHANNEL, "Reminders", NotificationManager.IMPORTANCE_HIGH);
        channel.setDescription("Tasks, events and reminders from Haverhill");
        context.getSystemService(NotificationManager.class).createNotificationChannel(channel);
    }

    /** The server sends {"title", "message", "click"}; anything else is shown as plain text. */
    static String[] parse(byte[] content) {
        String text = new String(content, StandardCharsets.UTF_8);
        try {
            JSONObject json = new JSONObject(text);
            return new String[] { json.optString("title", "Reminder"), json.optString("message", ""), json.optString("click", "") };
        } catch (Exception e) {
            return new String[] { "Reminder", text, "" };
        }
    }

    public static void show(Context context, byte[] content) {
        String[] parts = parse(content);
        Intent open = new Intent(context, MainActivity.class)
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP)
            .putExtra(EXTRA_URL, parts[2]);
        int id = (int) (System.currentTimeMillis() & 0x7fffffff);
        PendingIntent tap = PendingIntent.getActivity(context, id, open, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        createChannel(context);
        NotificationCompat.Builder builder = new NotificationCompat.Builder(context, CHANNEL)
            .setSmallIcon(R.drawable.ic_notification)
            .setContentTitle(parts[0])
            .setContentText(parts[1])
            .setStyle(new NotificationCompat.BigTextStyle().bigText(parts[1]))
            .setPriority(NotificationCompat.PRIORITY_HIGH)
            .setCategory(NotificationCompat.CATEGORY_REMINDER)
            .setAutoCancel(true)
            .setContentIntent(tap);
        try {
            NotificationManagerCompat.from(context).notify(id, builder.build());
        } catch (SecurityException e) {
            // The person has not allowed notifications; there is nothing more the app can do.
        }
    }
}
