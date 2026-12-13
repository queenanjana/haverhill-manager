import { describe, expect, it } from "vitest";

import { describeEntry, entrySchema, signed, type LedgerEntry } from "../../../frontend/src/api/points";

const base: LedgerEntry = {
  id: "1",
  member_id: "m",
  kind: "daily_reward",
  points: 10,
  period_start: "2026-12-08",
  period_end: "2026-12-08",
  occurrence_ids: [],
  note: null,
  created_by: null,
  created_at: "2026-12-09T06:15:00.000Z",
};

describe("[REQ-039] points history", () => {
  it("says why points changed", () => {
    expect(describeEntry(base)).toBe("Every task done on 2026-12-08");
    expect(describeEntry({ ...base, kind: "weekly_reward", period_start: "2026-12-07" })).toBe(
      "Every task done in the week of 2026-12-07",
    );
    expect(describeEntry({ ...base, kind: "missed_penalty", note: "Missed: Bins (Tue)" })).toBe(
      "Missed: Bins (Tue)",
    );
    expect(describeEntry({ ...base, kind: "redemption", note: null })).toBe("Spent");
  });
  it("shows the sign of every change", () => {
    expect(signed(10)).toBe("+10");
    expect(signed(-5)).toBe("-5");
    expect(signed(0)).toBe("0");
  });
  it("accepts ledger entries and rejects unknown kinds", () => {
    expect(entrySchema.parse(base).kind).toBe("daily_reward");
    expect(() => entrySchema.parse({ ...base, kind: "shop" })).toThrow();
  });
});
