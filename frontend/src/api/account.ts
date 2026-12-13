// Password reset and my account (REQ-006, REQ-010).
import { z } from "zod";

import { challengeSchema, userSchema, type Challenge, type User } from "./auth";
import { api } from "./client";

const resetSchema = z.object({ reset_id: z.string(), expires_at: z.string() });
export type ResetStarted = z.infer<typeof resetSchema>;

export const trustedDeviceSchema = z.object({
  id: z.string(),
  label: z.string(),
  current: z.boolean(),
  last_used_at: z.string(),
  expires_at: z.string(),
  created_at: z.string(),
});
export type TrustedDevice = z.infer<typeof trustedDeviceSchema>;

export const listOf = <T extends z.ZodType>(item: T) =>
  z.object({ data: z.array(item), next_cursor: z.string().nullable(), has_more: z.boolean() });

export async function requestReset(identifier: string): Promise<ResetStarted> {
  return (await api("POST", "/auth/password-resets", resetSchema, { identifier })).data;
}

export async function confirmReset(resetId: string, code: string, password: string): Promise<void> {
  await api("POST", `/auth/password-resets/${encodeURIComponent(resetId)}/confirmations`, z.null(), {
    code,
    password,
  });
}

export interface ProfileChanges {
  display_name?: string;
  timezone?: string | null;
  mfa_channel?: "email" | "sms";
  email?: string | null;
  phone_e164?: string | null;
}

export type UpdateResult = { kind: "saved"; user: User } | { kind: "challenge"; challenge: Challenge };

export async function updateMe(changes: ProfileChanges): Promise<UpdateResult> {
  const result = await api("PATCH", "/me", z.union([challengeSchema, userSchema]), changes);
  return "challenge_id" in result.data
    ? { kind: "challenge", challenge: result.data }
    : { kind: "saved", user: result.data };
}

export async function confirmContactCode(challengeId: string, code: string): Promise<void> {
  await api("POST", "/auth/mfa-verifications", z.null(), { challenge_id: challengeId, code });
}

export async function changePassword(currentPassword: string, newPassword: string): Promise<void> {
  await api("PUT", "/me/password", z.null(), {
    current_password: currentPassword,
    new_password: newPassword,
  });
}

export async function listTrustedDevices(): Promise<TrustedDevice[]> {
  return (await api("GET", "/me/trusted-devices", listOf(trustedDeviceSchema))).data.data;
}

export async function removeTrustedDevice(id: string): Promise<void> {
  await api("DELETE", `/me/trusted-devices/${encodeURIComponent(id)}`, z.null());
}
