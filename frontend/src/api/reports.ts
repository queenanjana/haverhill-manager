// Reports (REQ-021 to REQ-024): series of household-local buckets, streaks and the daily summary.
import { z } from "zod";

import { api } from "./client";

export type Interval = "day" | "week" | "month";

const completionBucket = z.object({
  start: z.string(),
  due: z.number(),
  done: z.number(),
  done_on_time: z.number(),
  skipped: z.number(),
  missed: z.number(),
  completion_rate: z.number().nullable(),
  on_time_rate: z.number().nullable(),
});
const practiceBucket = z.object({
  start: z.string(),
  minutes: z.number(),
  target_minutes: z.number(),
  sessions: z.number(),
});
const group = z.object({
  label: z.string(),
  member_id: z.string().optional(),
  item_id: z.string().optional(),
});

const completionSchema = z.object({
  series: z.array(z.object({ group, buckets: z.array(completionBucket) })),
});
const practiceSchema = z.object({ series: z.array(z.object({ group, buckets: z.array(practiceBucket) })) });
export type CompletionReport = z.infer<typeof completionSchema>;
export type PracticeReport = z.infer<typeof practiceSchema>;

const summarySchema = z.object({
  date: z.string(),
  members: z.array(
    z.object({
      member_id: z.string(),
      display_name: z.string(),
      colour: z.string(),
      due_today: z.number(),
      done_today: z.number(),
      missed_today: z.number(),
      practice_minutes_today: z.number(),
      best_current_streak: z.number(),
      best_streak: z.number(),
    }),
  ),
});
export type Summary = z.infer<typeof summarySchema>;

const streaksSchema = z.object({
  data: z.array(
    z.object({
      member_id: z.string(),
      item_id: z.string(),
      item_title: z.string(),
      current_streak: z.number(),
      best_streak: z.number(),
      last_completed_at: z.string().nullable(),
    }),
  ),
});
export type Streak = z.infer<typeof streaksSchema>["data"][number];

export interface ReportQuery {
  from: string;
  to: string;
  interval: Interval;
  group_by?: "member" | "item";
  member_id?: string;
}

const query = (params: Record<string, string | undefined>): string =>
  new URLSearchParams(Object.entries(params).filter((e): e is [string, string] => Boolean(e[1]))).toString();

export async function completionReport(q: ReportQuery): Promise<CompletionReport> {
  return (await api("GET", `/reports/completion?${query({ ...q })}`, completionSchema)).data;
}

export async function practiceReport(q: ReportQuery): Promise<PracticeReport> {
  return (await api("GET", `/reports/practice?${query({ ...q, group_by: undefined })}`, practiceSchema)).data;
}

export async function summary(date: string): Promise<Summary> {
  return (await api("GET", `/reports/summary?${query({ date })}`, summarySchema)).data;
}

export async function streaks(): Promise<Streak[]> {
  return (await api("GET", "/reports/streaks", streaksSchema)).data.data;
}

/** The CSV download address for a report with the same parameters (REQ-024). */
export const exportUrl = (report: string, q: Partial<ReportQuery>): string =>
  `/v1/reports/exports?${query({ report, ...q })}`;
