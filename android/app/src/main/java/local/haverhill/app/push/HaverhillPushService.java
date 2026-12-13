package local.haverhill.app.push;

import android.util.Log;
import org.unifiedpush.android.connector.FailedReason;
import org.unifiedpush.android.connector.PushService;
import org.unifiedpush.android.connector.data.PushEndpoint;
import org.unifiedpush.android.connector.data.PushMessage;

/** Receives UnifiedPush events from the distributor (the ntfy app). REQ-031. */
public class HaverhillPushService extends PushService {

    private static final String TAG = "HaverhillPush";

    @Override
    public void onNewEndpoint(PushEndpoint endpoint, String instance) {
        PushPrefs.setEndpoint(this, endpoint.getUrl());
        Registrar.sync(this);
    }

    @Override
    public void onMessage(PushMessage message, String instance) {
        Notifier.show(this, message.getContent());
    }

    @Override
    public void onRegistrationFailed(FailedReason reason, String instance) {
        Log.w(TAG, "UnifiedPush registration failed: " + reason);
    }

    @Override
    public void onUnregistered(String instance) {
        PushPrefs.clear(this);
    }
}
