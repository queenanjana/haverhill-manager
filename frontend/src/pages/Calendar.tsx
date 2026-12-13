import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router";

import type { User } from "../api/auth";
import { listRange, type Occurrence } from "../api/occurrences";
import { Layout } from "../components/Layout";
import { RequireUser } from "../components/RequireUser";
import { addDays, addMonths, calendarDays, rangeOf, type CalendarView } from "../utils/calendar";
import { displayZone, formatDate, formatTime } from "../utils/datetime";

const WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];

function Entry({ occurrence, zone }: { occurrence: Occurrence; zone: string }) {
  const o = occurrence;
  return (
    <li className={`status-${o.status}`}>
      <span className="dot" style={{ background: o.member?.colour ?? "#9CA3AF" }} aria-hidden />
      {o.due_date ? "" : `${formatTime(o.scheduled_at, zone)} `}
      <Link to={`/items/${o.item.id}`}>{o.item.title}</Link>
    </li>
  );
}

function CalendarGrid({ user }: { user: User }) {
  const zone = displayZone(user.timezone, user.household_timezone);
  const today = formatDate(new Date(), zone);
  const [view, setView] = useState<CalendarView>("week");
  const [anchor, setAnchor] = useState(today);
  const days = calendarDays(view, anchor);
  const { from, to } = rangeOf(days, zone);
  // Task-owned calendar entries appear through their task, so only top-level tasks and events are listed.
  const rows = useQuery({
    queryKey: ["calendar", from, to],
    queryFn: () => listRange(from, to, ["event", "task"]),
  });
  const byDay = new Map<string, Occurrence[]>();
  for (const o of rows.data ?? []) {
    if (o.item.parent_item_id !== null) continue;
    const day = o.due_date ?? formatDate(o.scheduled_at, zone);
    byDay.set(day, [...(byDay.get(day) ?? []), o]);
  }
  const step = (n: number) => setAnchor(view === "week" ? addDays(anchor, 7 * n) : addMonths(anchor, n));
  return (
    <section aria-label="Calendar" className="stack">
      <div className="toolbar">
        <button type="button" onClick={() => step(-1)} aria-label="Previous">
          ‹
        </button>
        <button type="button" className="link" onClick={() => setAnchor(today)}>
          Today
        </button>
        <button type="button" onClick={() => step(1)} aria-label="Next">
          ›
        </button>
        <strong>{view === "week" ? `Week of ${days[0] ?? ""}` : anchor.slice(0, 7)}</strong>
        <span role="radiogroup" aria-label="View">
          {(["week", "month"] as const).map((v) => (
            <label key={v} className="toggle">
              <input type="radio" name="view" checked={view === v} onChange={() => setView(v)} />
              {v === "week" ? "Week" : "Month"}
            </label>
          ))}
        </span>
      </div>
      {rows.isPending && <p className="muted">Loading…</p>}
      <div className={`calendar calendar-${view}`}>
        {WEEKDAYS.map((d) => (
          <div key={d} className="calendar-head">
            {d}
          </div>
        ))}
        {days.map((day) => (
          <div
            key={day}
            className={`calendar-day${day === today ? " today" : ""}${day.slice(0, 7) !== anchor.slice(0, 7) && view === "month" ? " other-month" : ""}`}
            aria-label={day}
          >
            <span className="calendar-date">{Number(day.slice(8))}</span>
            <ul>
              {(byDay.get(day) ?? []).map((o) => (
                <Entry key={o.id} occurrence={o} zone={zone} />
              ))}
            </ul>
          </div>
        ))}
      </div>
    </section>
  );
}

/** REQ-015: the family's events and tasks by week or month, in the user's time zone. */
export function Calendar() {
  return (
    <RequireUser>
      {(user) => (
        <Layout title="Calendar" user={user}>
          <CalendarGrid user={user} />
        </Layout>
      )}
    </RequireUser>
  );
}
