import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router";

import type { User } from "../api/auth";
import {
  acknowledgeOccurrence,
  completeOccurrence,
  listOccurrences,
  skipOccurrence,
  undoCompletion,
  type Occurrence,
} from "../api/occurrences";
import { Layout } from "../components/Layout";
import { RequireUser } from "../components/RequireUser";
import { dayBounds, displayZone, formatTime } from "../utils/datetime";

const KEY = ["today"] as const;

/** Linked reminders and task-owned calendar entries are shown through their task, not twice. */
const shown = (o: Occurrence): boolean => o.item.parent_item_id === null;

export function Row({ occurrence, zone }: { occurrence: Occurrence; zone: string }) {
  const client = useQueryClient();
  const refresh = () => client.invalidateQueries({ queryKey: KEY });
  const act = useMutation({ mutationFn: (action: () => Promise<unknown>) => action(), onSettled: refresh });
  const o = occurrence;
  const [minutes, setMinutes] = useState(String(o.item.target_minutes ?? ""));
  const practice = o.item.instrument !== null;
  return (
    <li className={`status-${o.status}`}>
      <span>
        <span className="dot" style={{ background: o.member?.colour ?? "#9CA3AF" }} aria-hidden />
        {formatTime(o.scheduled_at, zone)} · <Link to={`/items/${o.item.id}`}>{o.item.title}</Link>
        {o.practice_minutes !== null && <span className="muted"> · {o.practice_minutes} min</span>}
        <span className="muted">
          {" "}
          · {o.member?.display_name ?? "Anyone"} · {o.status}
        </span>
      </span>
      <span>
        {o.can_complete && (
          <>
            {practice && (
              <input
                type="number"
                min={1}
                max={600}
                className="minutes"
                aria-label={`Minutes practised for ${o.item.title}`}
                value={minutes}
                onChange={(e) => setMinutes(e.target.value)}
              />
            )}
            <button
              type="button"
              onClick={() =>
                act.mutate(() => completeOccurrence(o.id, practice && minutes ? Number(minutes) : undefined))
              }
            >
              Done
            </button>
            <button type="button" className="link" onClick={() => act.mutate(() => skipOccurrence(o.id, ""))}>
              Skip
            </button>
          </>
        )}
        {o.item.type === "task" && o.status === "done" && (
          <button type="button" className="link" onClick={() => act.mutate(() => undoCompletion(o.id))}>
            Undo
          </button>
        )}
        {o.can_acknowledge && (
          <button type="button" onClick={() => act.mutate(() => acknowledgeOccurrence(o.id))}>
            Got it
          </button>
        )}
      </span>
    </li>
  );
}

export function TodayList({ user }: { user: User }) {
  const zone = displayZone(user.timezone, user.household_timezone);
  const { from, to } = dayBounds(zone);
  const today = useQuery({ queryKey: KEY, queryFn: () => listOccurrences(from, to) });
  const rows = (today.data ?? []).filter(shown);
  return (
    <>
      <Link to="/add" className="button">
        + Add
      </Link>
      {today.isPending && <p className="muted">Loading…</p>}
      {today.data && rows.length === 0 && <p className="muted">Nothing for today.</p>}
      <ul className="rows">
        {rows.map((o) => (
          <Row key={o.id} occurrence={o} zone={zone} />
        ))}
      </ul>
    </>
  );
}

/** REQ-015: today's tasks, events and reminders for the people this user may see. */
export function Today() {
  return (
    <RequireUser>
      {(user) => (
        <Layout title="Today" user={user}>
          <TodayList user={user} />
        </Layout>
      )}
    </RequireUser>
  );
}
