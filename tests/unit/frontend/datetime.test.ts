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
