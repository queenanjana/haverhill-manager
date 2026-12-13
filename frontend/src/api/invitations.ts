// Invitations, for administrators (REQ-002).
import { z } from "zod";

import { listOf } from "./account";
import { api } from "./client";

export const invitationSchema = z.object({
  id: z.string(),
  channel: z.enum(["email", "sms"]),
  destination_hint: z.string(),
  role: z.enum(["admin", "guardian", "member"]),
  member_id: z.string().nullable(),
  display_name: z.string(),
  status: z.enum(["pending", "accepted", "revoked", "expired"]),
  invited_by: z.string().nullable(),
  expires_at: z.string(),
  created_at: z.string(),
});
export type Invitation = z.infer<typeof invitationSchema>;

export interface NewInvitation {
  channel: "email" | "sms";
  destination: string;
  role: "admin" | "guardian" | "member";
  display_name: string;
}

export async function listInvitations(): Promise<Invitation[]> {
  return (await api("GET", "/invitations?page_size=200", listOf(invitationSchema))).data.data;
}

export async function createInvitation(invitation: NewInvitation): Promise<Invitation> {
  return (await api("POST", "/invitations", invitationSchema, { ...invitation, member_id: null })).data;
}

export async function revokeInvitation(id: string): Promise<void> {
  await api("DELETE", `/invitations/${encodeURIComponent(id)}`, z.null());
}

export async function resendInvitation(id: string): Promise<Invitation> {
  return (await api("POST", `/invitations/${encodeURIComponent(id)}/resends`, invitationSchema)).data;
}
