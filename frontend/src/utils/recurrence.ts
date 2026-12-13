// Repeat presets for the quick add and full editors (REQ-013, REQ-036), mapped to RFC 5545 rules.

export type Preset = "once" | "minutes" | "hours" | "daily" | "school_days" | "weekly" | "monthly";

export interface Repeat {
  preset: Preset;
  every: number;
}

export const PRESET_LABELS: Record<Preset, string> = {
  once: "Once",
  minutes: "Every few minutes",
  hours: "Every few hours",
  daily: "Every day",
  school_days: "School days",
  weekly: "Every week",
  monthly: "Every month",
};

export const ONCE: Repeat = { preset: "once", every: 1 };

const DAYS = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"];

/** The weekday code for a local "YYYY-MM-DDTHH:MM" value, so "every week" repeats on the start's day. */
const weekday = (local: string): string =>
  DAYS[(new Date(`${local.slice(0, 10)}T12:00:00Z`).getUTCDay() + 6) % 7] ?? "MO";

export function toRule(repeat: Repeat, localStart: string): string | null {
  switch (repeat.preset) {
    case "once":
      return null;
    case "minutes":
      return `FREQ=MINUTELY;INTERVAL=${Math.max(5, repeat.every)}`;
    case "hours":
      return `FREQ=HOURLY;INTERVAL=${Math.max(1, repeat.every)}`;
    case "daily":
      return "FREQ=DAILY";
    case "school_days":
      return "FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR";
    case "weekly":
      return `FREQ=WEEKLY;BYDAY=${weekday(localStart)}`;
    case "monthly":
      return `FREQ=MONTHLY;BYMONTHDAY=${Number(localStart.slice(8, 10))}`;
  }
}

/** Best-effort reading of a stored rule back into a preset; anything else shows as its raw rule. */
export function fromRule(rule: string | null): Repeat | null {
  if (!rule) return ONCE;
  const parts = Object.fromEntries(rule.split(";").map((p) => p.split("=") as [string, string]));
  const every = Number(parts.INTERVAL ?? "1");
  const keys = Object.keys(parts).sort().join(",");
  if (parts.FREQ === "MINUTELY" && ["FREQ", "FREQ,INTERVAL"].includes(keys))
    return { preset: "minutes", every };
  if (parts.FREQ === "HOURLY" && ["FREQ", "FREQ,INTERVAL"].includes(keys)) return { preset: "hours", every };
  if (rule === "FREQ=DAILY") return { preset: "daily", every: 1 };
  if (rule === "FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR") return { preset: "school_days", every: 1 };
  if (parts.FREQ === "WEEKLY" && keys === "BYDAY,FREQ" && DAYS.includes(parts.BYDAY ?? ""))
    return { preset: "weekly", every: 1 };
  if (parts.FREQ === "MONTHLY" && keys === "BYMONTHDAY,FREQ") return { preset: "monthly", every: 1 };
  return null;
}

/** The next whole hour in `local` form ("YYYY-MM-DDTHH:00"), the quick add default. */
export function nextWholeHour(nowLocal: string): string {
  const [day, time] = nowLocal.split("T") as [string, string];
  const hour = Number(time.slice(0, 2)) + 1;
  if (hour < 24) return `${day}T${String(hour).padStart(2, "0")}:00`;
  const next = new Date(`${day}T12:00:00Z`);
  next.setUTCDate(next.getUTCDate() + 1);
  return `${next.toISOString().slice(0, 10)}T00:00`;
}
