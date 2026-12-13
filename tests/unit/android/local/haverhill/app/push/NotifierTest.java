package local.haverhill.app.push;

import static org.junit.Assert.assertArrayEquals;

import java.nio.charset.StandardCharsets;
import org.junit.Test;

/** REQ-031: reminders arrive as {"title", "message", "click"} and become Android notifications. */
public class NotifierTest {

    private static byte[] bytes(String text) {
        return text.getBytes(StandardCharsets.UTF_8);
    }

    @Test
    public void req031_readsTheServersMessage() {
        String body = "{\"title\":\"Water\",\"message\":\"Drink a glass\",\"click\":\"https://192.168.1.20/occurrences/1\"}";
        assertArrayEquals(
            new String[] { "Water", "Drink a glass", "https://192.168.1.20/occurrences/1" },
            Notifier.parse(bytes(body))
        );
    }

    @Test
    public void req031_plainTextIsShownAsIs() {
        assertArrayEquals(new String[] { "Reminder", "Bins out", "" }, Notifier.parse(bytes("Bins out")));
    }
}
