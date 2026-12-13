// Tasks, calendar events and reminders (REQ-012, REQ-040, REQ-041, REQ-042).
import { z } from "zod";

import { listOf } from "./account";
import { api } from "./client";

const reminderSchema = z.object({
  id: z.string().optional(),
  offset_minutes: z.number(),
  channels: z.array(z.string()).nullable(),
  repeat_every_minutes: z.number().nullable(),
  repeat_max: z.number().nullable(),
});
export type ReminderSetting = z.infer<typeof reminderSchema>;

export const itemSchema = z.object({
  id: z.string(),
  type: z.enum(["task", "event", "reminder"]),
  parent_item_id: z.string().nullable(),
  linked_event_id: z.string().nullable(),
  title: z.string(),
  notes: z.string().nullable(),
  location: z.string().nullable(),
  all_day: z.boolean(),
  start_at: z.string().nullable(),
  start_date: z.string().nullable(),
  duration_minutes: z.number().nullable(),
  rrule: z.string().nullable(),
  rrule_until: z.string().nullable(),
  assignment_mode: z.enum(["each", "any", "rotate"]),
  assignee_member_ids: z.array(z.string()),
  grace_minutes: z.number(),
  urgent: z.boolean(),
  counts_for_rewards: z.boolean(),
  reminders: z.array(reminderSchema),
  repeat_every_minutes: z.number().nullable(),
  repeat_max: z.number().nullable(),
  next_occurrence_at: z.string().nullable(),
  created_by: z.string().nullable(),
  version: z.number(),
});
export type Item = z.infer<typeof itemSchema>;

export interface ItemInput {
  type: Item["type"];
  title: string;
  notes: string | null;
  location: string | null;
  start_at: string;
  duration_minutes: number | null;
  rrule?: string | null;
  rrule_until?: string | null;
  assignment_mode: Item["assignment_mode"];
  assignee_member_ids: string[];
  grace_minutes: number;
  counts_for_rewards?: boolean;
  reminders?: Omit<ReminderSetting, "id">[];
  repeat_every_minutes?: number | null;
  repeat_max?: number | null;
}

export async function listItems(): Promise<Item[]> {
  return (await api("GET", "/items?page_size=200", listOf(itemSchema))).data.data;
}

export async function getItem(id: string): Promise<Item> {
  return (await api("GET", `/items/${encodeURIComponent(id)}`, itemSchema)).data;
}

export async function createItem(input: ItemInput): Promise<Item> {
  return (await api("POST", "/items", itemSchema, input)).data;
}

export async function updateItem(item: Item, changes: Partial<ItemInput>): Promise<Item> {
  const body = Object.fromEntries(Object.entries(changes).filter(([, value]) => value !== undefined));
  return (
    await api("PATCH", `/items/${encodeURIComponent(item.id)}`, itemSchema, body, {
      "If-Match": `"${item.version}"`,
    })
  ).data;
}

export async function deleteItem(id: string): Promise<void> {
  await api("DELETE", `/items/${encodeURIComponent(id)}`, z.null());
}
