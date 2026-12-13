import type { Balance, LedgerEntry } from "../../api/points";
import { describeEntry, signed } from "../../api/points";
import { formatDateTime } from "../../utils/datetime";

/** REQ-039: each member's balance and this week's points. */
export function BalanceList({ balances }: { balances: Balance[] }) {
  if (balances.length === 0) return <p className="muted">No family members yet.</p>;
  return (
    <ul className="rows" aria-label="Balances">
      {balances.map((b) => (
        <li key={b.member_id}>
          <span>
            <strong>{b.display_name}</strong>
            <span className="muted">
              {" "}
              · this week {signed(b.earned_this_week)} / {signed(b.lost_this_week)}
            </span>
          </span>
          <span className="points">{b.balance} points</span>
        </li>
      ))}
    </ul>
  );
}

/** REQ-039: points history, newest first. */
export function LedgerList({
  entries,
  zone,
  names,
}: {
  entries: LedgerEntry[];
  zone: string;
  names?: Map<string, string>;
}) {
  if (entries.length === 0) return <p className="muted">No points yet.</p>;
  return (
    <ul className="rows" aria-label="Points history">
      {entries.map((e) => (
        <li key={e.id}>
          <span>
            {formatDateTime(e.created_at, zone)}
            {names && <> · {names.get(e.member_id) ?? "Someone"}</>} · {describeEntry(e)}
          </span>
          <span className={e.points < 0 ? "error" : undefined}>{signed(e.points)}</span>
        </li>
      ))}
    </ul>
  );
}
