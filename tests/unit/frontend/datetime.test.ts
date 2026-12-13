// Unit tests for the UI date helpers (REQ-010: show times in the user's zone, UTC in payloads).
import { describe, expect, it } from "vitest";

import {
  displayZone,
  formatDate,
  formatDateTime,
  formatTime,
  parseUtc,
  utcCompact,
  utcStamp,
} from "../../../frontend/src/utils/datetime";

describe("[REQ-010] datetime helpers", () => {
  it("formats UTC stamps and compact keys", () => {
    const d = new Date(Date.UTC(2026, 11, 5, 18, 49, 12, 345));
    expect(utcStamp(d)).toBe("2026-12-05T18:49:12.345Z");
    expect(utcCompact(d)).toBe("20261205184912345");
  });

  it("rejects timestamps without a zone", () => {
    expect(() => parseUtc("2026-12-05T18:49:12")).toThrow();
  });

  it("shows Alberta time at UTC-06:00 year-round", () => {
    expect(formatDateTime("2026-12-13T01:30:00.000Z", "America/Edmonton")).toBe("2026-12-12 19:30");
    expect(formatTime("2027-07-01T13:00:00.000Z", "America/Edmonton")).toBe("07:00");
    expect(formatDate("2026-12-13T01:30:00.000Z", "America/Toronto")).toBe("2026-12-12");
  });

  it("falls back to the household zone, then America/Edmonton", () => {
    expect(displayZone("Europe/London", "America/Edmonton")).toBe("Europe/London");
    expect(displayZone(null, "America/Regina")).toBe("America/Regina");
    expect(displayZone(null, null)).toBe("America/Edmonton");
  });
});

describe("[REQ-010] time zone picker", () => {
  it("always offers the household and the user's zones, sorted", async () => {
    const { timeZoneOptions } = await import("../../../frontend/src/utils/datetime");
    const zones = timeZoneOptions("Asia/Kolkata", null);
    expect(zones).toContain("America/Edmonton");
    expect(zones).toContain("Asia/Kolkata");
    expect(zones).toContain("UTC");
    expect([...zones].sort()).toEqual(zones);
  });
});

describe("[REQ-012] local input conversion", () => {
  it("converts a household time to UTC and back", async () => {
    const { localInputToUtc, utcToLocalInput, dayBounds } =
      await import("../../../frontend/src/utils/datetime");
    expect(localInputToUtc("2026-12-12T19:30", "America/Edmonton")).toBe("2026-12-13T01:30:00.000Z");
    expect(localInputToUtc("2026-07-01T09:00", "America/Toronto")).toBe("2026-07-01T13:00:00.000Z");
    expect(utcToLocalInput("2026-12-13T01:30:00.000Z", "America/Edmonton")).toBe("2026-12-12T19:30");
    const bounds = dayBounds("America/Edmonton", new Date("2026-12-13T01:30:00.000Z"));
    expect(bounds).toEqual({ from: "2026-12-12T06:00:00.000Z", to: "2026-12-13T06:00:00.000Z" });
  });
});

describe("[REQ-013][REQ-036] repeat presets", () => {
  it("maps presets to rules and back", async () => {
    const { toRule, fromRule, nextWholeHour } = await import("../../../frontend/src/utils/recurrence");
    const start = "2026-12-14T17:00"; // a Monday
    expect(toRule({ preset: "once", every: 1 }, start)).toBeNull();
    expect(toRule({ preset: "minutes", every: 2 }, start)).toBe("FREQ=MINUTELY;INTERVAL=5");
    expect(toRule({ preset: "school_days", every: 1 }, start)).toBe("FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR");
    expect(toRule({ preset: "weekly", every: 1 }, start)).toBe("FREQ=WEEKLY;BYDAY=MO");
    expect(toRule({ preset: "monthly", every: 1 }, start)).toBe("FREQ=MONTHLY;BYMONTHDAY=14");
    expect(fromRule("FREQ=HOURLY;INTERVAL=2")).toEqual({ preset: "hours", every: 2 });
    expect(fromRule("FREQ=WEEKLY;BYDAY=TU")).toEqual({ preset: "weekly", every: 1 });
    expect(fromRule("FREQ=MONTHLY;BYDAY=2TU")).toBeNull();
    expect(nextWholeHour("2026-12-14T17:20")).toBe("2026-12-14T18:00");
    expect(nextWholeHour("2026-12-31T23:20")).toBe("2027-01-01T00:00");
  });
});
