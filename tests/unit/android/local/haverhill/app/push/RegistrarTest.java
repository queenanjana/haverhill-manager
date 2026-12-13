package local.haverhill.app.push;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNull;

import org.junit.Test;

/** REQ-031: the app reads the WebView's session and CSRF cookies to register for reminders. */
public class RegistrarTest {

    @Test
    public void req031_findsNamedCookie() {
        String cookies = "csrftoken=abc123; hvh_session=s3ss10n=x; other=1";
        assertEquals("abc123", Registrar.cookie(cookies, "csrftoken"));
        assertEquals("s3ss10n=x", Registrar.cookie(cookies, "hvh_session"));
    }

    @Test
    public void req031_missingCookieOrNoCookiesIsNull() {
        assertNull(Registrar.cookie("csrftoken=abc", "hvh_session"));
        assertNull(Registrar.cookie(null, "csrftoken"));
    }
}
