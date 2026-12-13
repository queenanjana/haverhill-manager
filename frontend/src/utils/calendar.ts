// Calendar grids (REQ-015): local calendar dates ("YYYY-MM-DD") are plain dates, so arithmetic runs in UTC
// on the date alone; only the range sent to the API is converted from the display zone.
import { localInputToUtc } from "./datetime";

export type CalendarView = "week" | "month";

const asDate = (day: string): Date => new Date(`${day}T00:00:00.000Z`);
const asDay = (d: Date): string => d.toISOString().slice(0, 10);

export const addDays = (day: string, days: number): string => {
  const d = asDate(day);
  d.setUTCDate(d.getUTCDate() + days);
  return asDay(d);
};

/** Weeks start on Sunday. */
export const startOfWeek = (day: string): string => addDays(day, -asDate(day).getUTCDay());

export const addMonths = (day: string, months: number): string => {
  const d = asDate(day);
  d.setUTCDate(1);
  d.setUTCMonth(d.getUTCMonth() + months);
  return asDay(d);
};

/** The days shown: one week, or the whole weeks covering the month of `day`. */
export const calendarDays = (view: CalendarView, day: string): string[] => {
  if (view === "week") return Array.from({ length: 7 }, (_, i) => addDays(startOfWeek(day), i));
  const first = `${day.slice(0, 8)}01`;
  const last = addDays(addMonths(first, 1), -1);
  const days: string[] = [];
  for (let d = startOfWeek(first); d <= last || asDate(d).getUTCDay() !== 0; d = addDays(d, 1)) days.push(d);
  return days;
};

/** The UTC range to ask the API for, from local midnight of the first day to local midnight after the last. */
export const rangeOf = (days: string[], timeZone: string): { from: string; to: string } => ({
  from: localInputToUtc(`${days[0] ?? ""}T00:00`, timeZone),
  to: localInputToUtc(`${addDays(days[days.length - 1] ?? "", 1)}T00:00`, timeZone),
});
