/// <reference lib="webworker" />
// The service worker (REQ-020, REQ-030): app-shell precache, read-only offline screens from the last API answers,
// and browser push for reminders.
import { ExpirationPlugin } from "workbox-expiration";
import { cleanupOutdatedCaches, createHandlerBoundToURL, precacheAndRoute } from "workbox-precaching";
import { NavigationRoute, registerRoute } from "workbox-routing";
import { NetworkFirst } from "workbox-strategies";

declare const self: ServiceWorkerGlobalScope & {
  __WB_MANIFEST: (string | { url: string; revision: string | null })[];
};

self.skipWaiting();
self.addEventListener("activate", (event) => event.waitUntil(self.clients.claim()));

cleanupOutdatedCaches();
precacheAndRoute(self.__WB_MANIFEST);

// Every screen is the single-page app; the server pages under /v1 and the health check are not.
registerRoute(new NavigationRoute(createHandlerBoundToURL("/index.html"), { denylist: [/^\/v1\//] }));

// Reads: fresh from the server when it answers, otherwise the last copy (offline, read-only).
// Writes are never cached or queued, so offline changes fail visibly instead of being replayed later.
registerRoute(
  ({ url, request }) =>
    request.method === "GET" &&
    url.pathname.startsWith("/v1/") &&
    !url.pathname.startsWith("/v1/admin/backups"),
  new NetworkFirst({
    cacheName: "haverhill-api",
    networkTimeoutSeconds: 5,
    plugins: [new ExpirationPlugin({ maxEntries: 300, maxAgeSeconds: 7 * 24 * 3600 })],
  }),
);

interface PushData {
  title?: string;
  body?: string;
  url?: string;
}

self.addEventListener("push", (event) => {
  const data: PushData = event.data ? (event.data.json() as PushData) : {};
  event.waitUntil(
    self.registration.showNotification(data.title || "Reminder", {
      body: data.body || "",
      data: { url: data.url || "/" },
    }),
  );
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const url = (event.notification.data as { url?: string } | null)?.url ?? "/";
  event.waitUntil(self.clients.openWindow(url));
});
