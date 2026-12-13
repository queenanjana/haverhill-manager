// Sign-in, second-factor codes, sessions and password-setup links (REQ-001, REQ-004, REQ-005).
import { z } from "zod";

import { api } from "./client";

export const userSchema = z.object({
  id: z.string(),
  display_name: z.string(),
  email: z.string().nullable(),
  phone_e164: z.string().nullable(),
  role: z.enum(["admin", "guardian", "member"]),
  mfa_channel: z.enum(["email", "sms"]),
  timezone: z.string().nullable(),
  household_timezone: z.string(),
  telegram_linked: z.boolean(),
  member_id: z.string().nullable(),
  watched_member_ids: z.array(z.string()),
  created_at: z.string(),
  last_login_at: z.string().nullable(),
});
export type User = z.infer<typeof userSchema>;

export const challengeSchema = z.object({
  challenge_id: z.string(),
  channel: z.enum(["email", "sms"]),
  destination_hint: z.string(),
  expires_at: z.string(),
  resend_available_at: z.string(),
});
export type Challenge = z.infer<typeof challengeSchema>;

const signedInSchema = z.object({ user: userSchema, session_expires_at: z.string().nullable() });
export type SignedIn = z.infer<typeof signedInSchema>;

const linkPreviewSchema = z.object({
  household_name: z.string(),
  role: z.string(),
  display_name: z.string(),
  destination_hint: z.string(),
  expires_at: z.string(),
});
export type LinkPreview = z.infer<typeof linkPreviewSchema>;

export type SignInResult = { kind: "challenge"; challenge: Challenge } | { kind: "signed-in"; user: User };

export async function startSignIn(identifier: string, password: string): Promise<SignInResult> {
  const result = await api("POST", "/auth/sessions", z.union([challengeSchema, signedInSchema]), {
    identifier,
    password,
  });
  return "challenge_id" in result.data
    ? { kind: "challenge", challenge: result.data }
    : { kind: "signed-in", user: result.data.user };
}

export async function verifyCode(challengeId: string, code: string, trustDevice: boolean): Promise<User> {
  const result = await api("POST", "/auth/mfa-verifications", signedInSchema, {
    challenge_id: challengeId,
    code,
    trust_device: trustDevice,
  });
  return result.data.user;
}

export async function resendCode(challengeId: string): Promise<Challenge> {
  return (await api("POST", `/auth/mfa-challenges/${challengeId}/resends`, challengeSchema)).data;
}

export async function fetchMe(): Promise<User> {
  return (await api("GET", "/me", userSchema)).data;
}

export async function signOut(): Promise<void> {
  await api("DELETE", "/auth/sessions/current", z.null());
}

export async function previewLink(token: string): Promise<LinkPreview> {
  return (await api("GET", `/invitation-tokens/${encodeURIComponent(token)}`, linkPreviewSchema)).data;
}

export async function acceptLink(token: string, displayName: string, password: string): Promise<Challenge> {
  const body = displayName ? { display_name: displayName, password } : { password };
  return (
    await api("POST", `/invitation-tokens/${encodeURIComponent(token)}/acceptances`, challengeSchema, body)
  ).data;
}
