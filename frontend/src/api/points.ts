// Reward points (REQ-038, REQ-039): balances, history, manual entries and point values.
import { z } from "zod";

import { listOf } from "./account";
import { api } from "./client";

export const balanceSchema = z.object({
  member_id: z.string(),
  display_name: z.string(),
  balance: z.number(),
  week_start: z.string(),
  earned_this_week: z.number(),
  lost_this_week: z.number(),
});
export type Balance = z.infer<typeof balanceSchema>;

export const KINDS = ["daily_reward", "weekly_reward", "missed_penalty", "adjustment", "redemption"] as const;
export const entrySchema = z.object({
  id: z.string(),
  member_id: z.string(),
  kind: z.enum(KINDS),
  points: z.number(),
  period_start: z.string().nullable(),
  period_end: z.string().nullable(),
  occurrence_ids: z.array(z.string()),
  note: z.string().nullable(),
  created_by: z.string().nullable(),
  created_at: z.string(),
});
export type LedgerEntry = z.infer<typeof entrySchema>;

export const rewardSettingsSchema = z.object({
  daily_reward_points: z.number(),
  weekly_reward_points: z.number(),
  missed_penalty_points: z.number(),
});
export type RewardSettings = z.infer<typeof rewardSettingsSchema>;

export interface NewEntry {
  member_id: string;
  kind: "adjustment" | "redemption";
  points: number;
  note: string;
}

export async function listBalances(): Promise<Balance[]> {
  return (await api("GET", "/points/balances", z.object({ data: z.array(balanceSchema) }))).data.data;
}

export async function listEntries(memberId?: string): Promise<LedgerEntry[]> {
  const query = new URLSearchParams({ page_size: "100" });
  if (memberId) query.set("member_id", memberId);
  return (await api("GET", `/points/ledger-entries?${query.toString()}`, listOf(entrySchema))).data.data;
}

export async function addEntry(entry: NewEntry): Promise<LedgerEntry> {
  return (await api("POST", "/points/ledger-entries", entrySchema, entry)).data;
}

export async function getRewardSettings(): Promise<RewardSettings> {
  return (await api("GET", "/reward-settings", rewardSettingsSchema)).data;
}

export async function updateRewardSettings(changes: Partial<RewardSettings>): Promise<RewardSettings> {
  return (await api("PATCH", "/reward-settings", rewardSettingsSchema, changes)).data;
}

const LABELS: Record<LedgerEntry["kind"], string> = {
  daily_reward: "Every task done",
  weekly_reward: "Every task done in the week of",
  missed_penalty: "Missed tasks",
  adjustment: "Adjustment",
  redemption: "Spent",
};

/** What a ledger line says: the reason first (a parent's note, or the period it was earned for). */
export function describeEntry(entry: LedgerEntry): string {
  if (entry.kind === "daily_reward") return `${LABELS.daily_reward} on ${entry.period_start ?? ""}`;
  if (entry.kind === "weekly_reward") return `${LABELS.weekly_reward} ${entry.period_start ?? ""}`;
  return entry.note ?? LABELS[entry.kind];
}

export function signed(points: number): string {
  return points > 0 ? `+${points}` : String(points);
}
