// The agenda and acting on it (REQ-015, REQ-016, REQ-042).
import { z } from "zod";

import { listOf } from "./account";
import { api } from "./client";

export const occurrenceSchema = z.object({
  id: z.string(),
  item: z.object({
    id: z.string(),
    type: z.enum(["task", "event", "reminder"]),
    title: z.string(),
    parent_item_id: z.string().nullable(),
    urgent: z.boolean(),
    counts_for_rewards: z.boolean(),
    instrument: z.string().nullable(),
    target_minutes: z.number().nullable(),
  }),
  member: z.object({ id: z.string(), display_name: z.string(), colour: z.string() }).nullable(),
  scheduled_at: z.string(),
  due_date: z.string().nullable(),
  status: z.string(),
  task_status: z.string().nullable(),
  completed_at: z.string().nullable(),
  skip_reason: z.string().nullable(),
  practice_minutes: z.number().nullable(),
  can_complete: z.boolean(),
  can_acknowledge: z.boolean(),
});
export type Occurrence = z.infer<typeof occurrenceSchema>;

export async function listOccurrences(from: string, to: string): Promise<Occurrence[]> {
  const query = new URLSearchParams({ from, to, page_size: "200" });
  return (await api("GET", `/occurrences?${query.toString()}`, listOf(occurrenceSchema))).data.data;
}

const pageSchema = z.object({
  data: z.array(occurrenceSchema),
  next_cursor: z.string().nullable(),
  has_more: z.boolean(),
});

/** Every occurrence of the given kinds in a range, following the cursor (at most 2,000). */
export async function listRange(from: string, to: string, types: string[]): Promise<Occurrence[]> {
  const rows: Occurrence[] = [];
  let cursor: string | null = null;
  for (let page = 0; page < 10; page += 1) {
    const query = new URLSearchParams({ from, to, type: types.join(","), page_size: "200" });
    if (cursor) query.set("cursor", cursor);
    const body = (await api("GET", `/occurrences?${query.toString()}`, pageSchema)).data;
    rows.push(...body.data);
    cursor = body.next_cursor;
    if (!body.has_more || !cursor) break;
  }
  return rows;
}

const post = async (id: string, action: string, body: unknown): Promise<Occurrence> =>
  (await api("POST", `/occurrences/${encodeURIComponent(id)}/${action}`, occurrenceSchema, body)).data;

export const completeOccurrence = (id: string, practiceMinutes?: number) =>
  post(id, "completions", practiceMinutes ? { practice_minutes: practiceMinutes } : {});
export const skipOccurrence = (id: string, reason: string) => post(id, "skips", { reason });
export const acknowledgeOccurrence = (id: string) => post(id, "acknowledgements", {});

export async function undoCompletion(id: string): Promise<void> {
  await api("DELETE", `/occurrences/${encodeURIComponent(id)}/completions/current`, z.null());
}

export async function getOccurrence(id: string): Promise<Occurrence> {
  return (await api("GET", `/occurrences/${encodeURIComponent(id)}`, occurrenceSchema)).data;
}
