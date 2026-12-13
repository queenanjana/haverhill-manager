// Administrator endpoints under /v1/admin (REQ-025 to REQ-029, REQ-035).
import { z } from "zod";

import { listOf } from "./account";
import { api } from "./client";

const ROLES = ["admin", "guardian", "member"] as const;
export const CHANNELS = ["ntfy", "telegram", "email", "sms", "push"] as const;
export type Channel = (typeof CHANNELS)[number];

export const adminUserSchema = z.object({
  id: z.string(),
  display_name: z.string(),
  email: z.string().nullable(),
  phone_e164: z.string().nullable(),
  role: z.enum(ROLES),
  status: z.enum(["active", "pending", "disabled"]),
  mfa_channel: z.enum(["email", "sms"]),
  member_id: z.string().nullable(),
  last_login_at: z.string().nullable(),
  created_at: z.string(),
});
export type AdminUser = z.infer<typeof adminUserSchema>;

export interface UserChanges {
  role?: AdminUser["role"];
  status?: "active" | "disabled";
  reset_mfa?: boolean;
}

export async function listUsers(): Promise<AdminUser[]> {
  return (await api("GET", "/admin/users?page_size=200", listOf(adminUserSchema))).data.data;
}

export async function updateUser(id: string, changes: UserChanges): Promise<AdminUser> {
  return (await api("PATCH", `/admin/users/${encodeURIComponent(id)}`, adminUserSchema, changes)).data;
}

export async function endSessions(id: string): Promise<void> {
  await api("POST", `/admin/users/${encodeURIComponent(id)}/session-revocations`, z.null());
}

const configured = z.object({ configured: z.boolean() });
export const settingsSchema = z.object({
  household_name: z.string(),
  household_timezone: z.string(),
  trusted_device_days: z.number(),
  sms_provider: z.enum(["none", "twilio", "android_gateway"]),
  default_channels: z.array(z.enum(CHANNELS)),
  backup_time: z.string(),
  email: configured.extend({ from_address: z.string() }),
  sms: configured.extend({ provider: z.string(), from_number_hint: z.string().nullable() }),
  telegram: configured.extend({ bot_username: z.string().nullable() }),
  ntfy: configured,
  push: configured,
  allowed_networks: z.array(z.string()),
});
export type SystemSettings = z.infer<typeof settingsSchema>;
export type SettingsChanges = Partial<
  Pick<
    SystemSettings,
    | "household_name"
    | "household_timezone"
    | "trusted_device_days"
    | "sms_provider"
    | "default_channels"
    | "backup_time"
  >
>;

export async function getSettings(): Promise<SystemSettings> {
  return (await api("GET", "/admin/settings", settingsSchema)).data;
}

export async function updateSettings(changes: SettingsChanges): Promise<SystemSettings> {
  return (await api("PATCH", "/admin/settings", settingsSchema, changes)).data;
}

export const testResultSchema = z.object({
  delivered: z.boolean(),
  provider_ref: z.string().nullable(),
  error: z.string().nullable(),
});
export type TestResult = z.infer<typeof testResultSchema>;

export async function sendTestMessage(channel: Channel, destination: string): Promise<TestResult> {
  return (await api("POST", "/admin/test-messages", testResultSchema, { channel, destination })).data;
}

export const auditEventSchema = z.object({
  id: z.string(),
  actor_user_id: z.string().nullable(),
  action: z.string(),
  target_type: z.string().nullable(),
  target_id: z.string().nullable(),
  ip: z.string().nullable(),
  metadata: z.record(z.string(), z.unknown()),
  created_at: z.string(),
});
export type AuditEvent = z.infer<typeof auditEventSchema>;

export async function listAuditEvents(action: string, actorUserId: string): Promise<AuditEvent[]> {
  const query = new URLSearchParams({ page_size: "200" });
  if (action) query.set("action", action);
  if (actorUserId) query.set("actor_user_id", actorUserId);
  return (await api("GET", `/admin/audit-events?${query}`, listOf(auditEventSchema))).data.data;
}

export const deliverySchema = z.object({
  id: z.string(),
  occurrence_id: z.string(),
  title: z.string(),
  user_id: z.string(),
  channel: z.string(),
  repeat: z.number(),
  status: z.string(),
  attempt: z.number(),
  send_at: z.string(),
  sent_at: z.string().nullable(),
  provider_ref: z.string().nullable(),
  error: z.string().nullable(),
  created_at: z.string(),
});
export type Delivery = z.infer<typeof deliverySchema>;

export async function listDeliveries(status: string): Promise<Delivery[]> {
  const query = new URLSearchParams({ page_size: "200" });
  if (status) query.set("status", status);
  return (await api("GET", `/admin/notifications?${query}`, listOf(deliverySchema))).data.data;
}

export const backupSchema = z.object({
  id: z.string(),
  file_name: z.string().nullable(),
  size_bytes: z.number().nullable(),
  status: z.enum(["queued", "running", "done", "failed"]),
  trigger: z.string(),
  error: z.string().nullable(),
  created_at: z.string(),
  completed_at: z.string().nullable(),
});
export type Backup = z.infer<typeof backupSchema>;

export async function listBackups(): Promise<Backup[]> {
  return (await api("GET", "/admin/backups?page_size=200", listOf(backupSchema))).data.data;
}

export async function requestBackup(): Promise<Backup> {
  return (await api("POST", "/admin/backups", backupSchema, {})).data;
}

export const backupFileUrl = (id: string): string => `/v1/admin/backups/${encodeURIComponent(id)}/file`;

/** 1536 -> "1.5 KB"; metric (1000-based) units. */
export function formatBytes(bytes: number | null): string {
  if (bytes === null) return "";
  const units = ["B", "KB", "MB", "GB"];
  let value = bytes;
  let unit = 0;
  while (value >= 1000 && unit < units.length - 1) {
    value /= 1000;
    unit += 1;
  }
  return `${unit === 0 ? value : value.toFixed(1)} ${units[unit]}`;
}
