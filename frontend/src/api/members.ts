// Family member profiles (REQ-011).
import { z } from "zod";

import { listOf } from "./account";
import { api } from "./client";

export const memberSchema = z.object({
  id: z.string(),
  display_name: z.string(),
  colour: z.string(),
  avatar_emoji: z.string().nullable(),
  birth_date: z.string().nullable(),
  linked_user_id: z.string().nullable(),
  watcher_user_ids: z.array(z.string()),
  archived_at: z.string().nullable(),
  created_at: z.string(),
});
export type Member = z.infer<typeof memberSchema>;

export interface MemberChanges {
  display_name: string;
  colour: string;
  avatar_emoji?: string | null;
  birth_date?: string | null;
}

export async function listMembers(): Promise<Member[]> {
  return (await api("GET", "/members?page_size=200", listOf(memberSchema))).data.data;
}

export async function createMember(member: MemberChanges): Promise<Member> {
  return (await api("POST", "/members", memberSchema, member)).data;
}

export async function updateMember(id: string, changes: Partial<MemberChanges>): Promise<Member> {
  return (await api("PATCH", `/members/${encodeURIComponent(id)}`, memberSchema, changes)).data;
}

export async function deleteMember(id: string): Promise<void> {
  await api("DELETE", `/members/${encodeURIComponent(id)}`, z.null());
}
