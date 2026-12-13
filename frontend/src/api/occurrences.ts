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
  }),
  member: z.object({ id: z.string(), display_name: z.string(), colour: z.string() }).nullable(),
  scheduled_at: z.string(),
  due_date: z.string().nullable(),
  status: z.string(),
  task_status: z.string().nullable(),
  completed_at: z.string().nullable(),
  skip_reason: z.string().nullable(),
  can_complete: z.boolean(),
  can_acknowledge: z.boolean(),
});
export type Occurrence = z.infer<typeof occurrenceSchema>;

export async function listOccurrences(from: string, to: string): Promise<Occurrence[]> {
  const query = new URLSearchParams({ from, to, page_size: "200" });
  return (await api("GET", `/occurrences?${query.toString()}`, listOf(occurrenceSchema))).data.data;
}

const post = async (id: string, action: string, body: unknown): Promise<Occurrence> =>
  (await api("POST", `/occurrences/${encodeURIComponent(id)}/${action}`, occurrenceSchema, body)).data;

export const completeOccurrence = (id: string) => post(id, "completions", {});
export const skipOccurrence = (id: string, reason: string) => post(id, "skips", { reason });
export const acknowledgeOccurrence = (id: string) => post(id, "acknowledgements", {});

export async function undoCompletion(id: string): Promise<void> {
  await api("DELETE", `/occurrences/${encodeURIComponent(id)}/completions/current`, z.null());
}

export async function getOccurrence(id: string): Promise<Occurrence> {
  return (await api("GET", `/occurrences/${encodeURIComponent(id)}`, occurrenceSchema)).data;
}
