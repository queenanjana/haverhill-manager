import { useQuery } from "@tanstack/react-query";

import type { User } from "../api/auth";
import { streaks, summary } from "../api/reports";
import { Layout } from "../components/Layout";
import { RequireUser } from "../components/RequireUser";
import { formatDate } from "../utils/datetime";

function Tiles({ user }: { user: User }) {
  // The summary's day is the household's; the user's own zone only matters for display elsewhere.
  const day = formatDate(new Date(), user.household_timezone);
  const today = useQuery({ queryKey: ["summary", day], queryFn: () => summary(day) });
  const runs = useQuery({ queryKey: ["streaks"], queryFn: streaks });
  if (!today.data) return <p className="muted">Loading…</p>;
  return (
    <div className="tiles">
      {today.data.members.map((m) => {
        const own = (runs.data ?? []).filter((r) => r.member_id === m.member_id && r.current_streak > 0);
        return (
          <section
            key={m.member_id}
            className="tile"
            aria-label={m.display_name}
            style={{ borderColor: m.colour }}
          >
            <h2>{m.display_name}</h2>
            <p className="big">
              {m.done_today}/{m.due_today}
            </p>
            <p className="muted">done today{m.missed_today > 0 ? ` · ${m.missed_today} missed` : ""}</p>
            <p>
              Streak {m.best_current_streak} · best {m.best_streak}
            </p>
            {m.practice_minutes_today > 0 && <p>{m.practice_minutes_today} min practice</p>}
            {own.length > 0 && (
              <ul className="muted">
                {own.slice(0, 3).map((r) => (
                  <li key={r.item_id}>
                    {r.item_title}: {r.current_streak} in a row
                  </li>
                ))}
              </ul>
            )}
          </section>
        );
      })}
    </div>
  );
}

/** REQ-023: today's progress and streaks for each person the user may see. */
export function Dashboard() {
  return (
    <RequireUser>
      {(user) => (
        <Layout title="Dashboard" user={user}>
          <Tiles user={user} />
        </Layout>
      )}
    </RequireUser>
  );
}
