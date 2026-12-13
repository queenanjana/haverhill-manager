// Practice log (REQ-017).
import { z } from "zod";

import { listOf } from "./account";
import { api } from "./client";

export const practiceSessionSchema = z.object({
  id: z.string(),
  member: z.object({ id: z.string(), display_name: z.string(), colour: z.string() }),
  occurrence_id: z.string().nullable(),
  instrument: z.string(),
  started_at: z.string(),
  duration_minutes: z.number(),
  notes: z.string().nullable(),
  created_by: z.string().nullable(),
  created_at: z.string(),
});
export type PracticeSession = z.infer<typeof practiceSessionSchema>;

export interface NewPracticeSession {
  member_id: string;
  instrument: string;
  started_at: string;
  duration_minutes: number;
  notes: string | null;
}

export async function listPractice(): Promise<PracticeSession[]> {
  return (await api("GET", "/practice-sessions?page_size=50", listOf(practiceSessionSchema))).data.data;
}

export async function logPractice(session: NewPracticeSession): Promise<PracticeSession> {
  return (await api("POST", "/practice-sessions", practiceSessionSchema, session)).data;
}
