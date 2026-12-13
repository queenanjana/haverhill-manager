// The Android app (REQ-031): a WebView on the household server, with a local "not connected" page when the
// server cannot be reached. HAVERHILL_SERVER_URL is the server's HTTPS address, set when the APK is built.
import type { CapacitorConfig } from "@capacitor/cli";

const serverUrl = process.env.HAVERHILL_SERVER_URL ?? "https://192.168.1.20";

const config: CapacitorConfig = {
  appId: "local.haverhill.app",
  appName: "Haverhill",
  webDir: "android-shell",
  server: {
    url: serverUrl,
    errorPath: "not-connected.html",
    cleartext: false,
  },
  android: {
    allowMixedContent: false,
  },
};

export default config;
