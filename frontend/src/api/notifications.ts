// Notification channels and quiet hours (REQ-019, REQ-020, REQ-033, REQ-034).
import { z } from "zod";

import { api } from "./client";

export const CHANNELS = ["ntfy", "telegram", "email", "sms", "push"] as const;
export type Channel = (typeof CHANNELS)[number];
export const KINDS = ["task", "event", "reminder"] as const;
export type Kind = (typeof KINDS)[number];

const channelList = z.array(z.enum(CHANNELS));
export const preferencesSchema = z.object({
  channels_by_type: z.object({ task: channelList, event: channelList, reminder: channelList }),
  quiet_start: z.string().nullable(),
  quiet_end: z.string().nullable(),
  available_channels: z.array(z.enum(CHANNELS)),
  sms_enabled: z.boolean(),
});
export type Preferences = z.infer<typeof preferencesSchema>;

const ntfySchema = z.object({
  id: z.string(),
  platform: z.enum(["ntfy_app", "unifiedpush"]),
  topic: z.string(),
  subscribe_url: z.string().nullable(),
  endpoint: z.string().nullable(),
  created_at: z.string(),
});
export type NtfySubscription = z.infer<typeof ntfySchema>;

export async function getPreferences(): Promise<Preferences> {
  return (await api("GET", "/me/notification-preferences", preferencesSchema)).data;
}

export async function savePreferences(
  prefs: Pick<Preferences, "channels_by_type" | "quiet_start" | "quiet_end">,
): Promise<Preferences> {
  return (await api("PUT", "/me/notification-preferences", preferencesSchema, prefs)).data;
}

export async function listNtfy(): Promise<NtfySubscription[]> {
  const page = z.object({ data: z.array(ntfySchema) });
  return (await api("GET", "/me/ntfy-subscriptions", page)).data.data;
}

export async function enableNtfy(): Promise<NtfySubscription> {
  return (await api("POST", "/me/ntfy-subscriptions", ntfySchema, { platform: "ntfy_app" })).data;
}

export async function removeNtfy(id: string): Promise<void> {
  await api("DELETE", `/me/ntfy-subscriptions/${encodeURIComponent(id)}`, z.null());
}

const telegramLinkSchema = z.object({ link_url: z.string(), expires_at: z.string(), linked: z.boolean() });

export async function startTelegram(): Promise<z.infer<typeof telegramLinkSchema>> {
  return (await api("POST", "/me/telegram-links", telegramLinkSchema, {})).data;
}

export async function unlinkTelegram(): Promise<void> {
  await api("DELETE", "/me/telegram-links/current", z.null());
}

const pushConfigSchema = z.object({ enabled: z.boolean(), vapid_public_key: z.string().nullable() });

export const urlBase64ToBytes = (value: string): Uint8Array<ArrayBuffer> => {
  const padded = (value + "=".repeat((4 - (value.length % 4)) % 4)).replace(/-/g, "+").replace(/_/g, "/");
  const raw = atob(padded);
  const bytes = new Uint8Array(new ArrayBuffer(raw.length));
  for (let i = 0; i < raw.length; i += 1) bytes[i] = raw.charCodeAt(i);
  return bytes;
};

/** Subscribe this browser to push and register it (REQ-020). Returns false where push is unavailable. */
export async function enablePush(): Promise<boolean> {
  const config = (await api("GET", "/push-config", pushConfigSchema)).data;
  if (
    !config.enabled ||
    !config.vapid_public_key ||
    !("serviceWorker" in navigator) ||
    !("PushManager" in window)
  )
    return false;
  const registration = await navigator.serviceWorker.register("/sw.js");
  if ((await Notification.requestPermission()) !== "granted") return false;
  const subscription = await registration.pushManager.subscribe({
    userVisibleOnly: true,
    applicationServerKey: urlBase64ToBytes(config.vapid_public_key),
  });
  await api("POST", "/me/push-subscriptions", z.unknown(), { platform: "web", ...subscription.toJSON() });
  return true;
}
