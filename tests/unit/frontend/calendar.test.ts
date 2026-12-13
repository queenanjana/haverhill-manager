import { describe, expect, it } from "vitest";

import { addMonths, calendarDays, rangeOf, startOfWeek } from "../../../frontend/src/utils/calendar";

describe("[REQ-015] calendar grids", () => {
  it("starts weeks on Sunday", () => {
    expect(startOfWeek("2026-12-12")).toBe("2026-12-06");
    expect(calendarDays("week", "2026-12-12")).toEqual([
      "2026-12-06",
      "2026-12-07",
      "2026-12-08",
      "2026-12-09",
      "2026-12-10",
      "2026-12-11",
      "2026-12-12",
    ]);
  });

  it("covers the month in whole weeks", () => {
    const days = calendarDays("month", "2026-12-12");
    expect(days[0]).toBe("2026-11-29");
    expect(days[days.length - 1]).toBe("2027-01-02");
    expect(days.length % 7).toBe(0);
    expect(addMonths("2026-01-31", 1)).toBe("2026-02-01");
  });

  it("asks for local midnights in UTC", () => {
    expect(rangeOf(["2026-12-06", "2026-12-12"], "America/Edmonton")).toEqual({
      from: "2026-12-06T06:00:00.000Z",
      to: "2026-12-13T06:00:00.000Z",
    });
  });
});
