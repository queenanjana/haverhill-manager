import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";

import type { Balance, RewardSettings } from "../../api/points";
import {
  addEntry,
  getRewardSettings,
  listBalances,
  listEntries,
  updateRewardSettings,
} from "../../api/points";
import { Feedback, useAction } from "../../components/account/useAction";
import { BalanceList, LedgerList } from "../../components/points/PointsViews";
import { displayZone } from "../../utils/datetime";
import { ConsoleLayout } from "./ConsoleLayout";

function EntryForm({ balances }: { balances: Balance[] }) {
  const client = useQueryClient();
  const [memberId, setMemberId] = useState("");
  const [kind, setKind] = useState<"adjustment" | "redemption">("adjustment");
  const [points, setPoints] = useState("");
  const [note, setNote] = useState("");
  const action = useAction("points");
  const submit = (event: FormEvent) => {
    event.preventDefault();
    void action.run(async () => {
      const amount = Number(points);
      await addEntry({
        member_id: memberId,
        kind,
        points: kind === "redemption" ? -Math.abs(amount) : amount,
        note,
      });
      await client.invalidateQueries({ queryKey: ["points"] });
      setPoints("");
      setNote("");
      return kind === "redemption" ? "Redemption recorded." : "Adjustment recorded.";
    });
  };
  return (
    <form onSubmit={submit} className="stack" aria-label="Add points entry">
      <label>
        Who
        <select name="member_id" value={memberId} onChange={(e) => setMemberId(e.target.value)} required>
          <option value="">Choose…</option>
          {balances.map((b) => (
            <option key={b.member_id} value={b.member_id}>
              {b.display_name}
            </option>
          ))}
        </select>
      </label>
      <label>
        Kind
        <select
          name="kind"
          value={kind}
          onChange={(e) => setKind(e.target.value === "redemption" ? "redemption" : "adjustment")}
        >
          <option value="adjustment">Adjustment (bonus or penalty)</option>
          <option value="redemption">Redemption (points spent)</option>
        </select>
      </label>
      <label>
        Points {kind === "adjustment" && <span className="muted">(negative takes points away)</span>}
        <input
          name="points"
          type="number"
          min={kind === "redemption" ? 1 : undefined}
          value={points}
          onChange={(e) => setPoints(e.target.value)}
          required
        />
      </label>
      <label>
        Note
        <input name="note" value={note} onChange={(e) => setNote(e.target.value)} maxLength={500} required />
      </label>
      <Feedback error={action.error} message={action.message} />
      <button type="submit" disabled={action.busy}>
        Record
      </button>
    </form>
  );
}

const VALUE_FIELDS: [keyof RewardSettings, string][] = [
  ["daily_reward_points", "Every task done in a day"],
  ["weekly_reward_points", "Every task done in a week"],
  ["missed_penalty_points", "Taken away per task missed at week's end"],
];

function PointValues() {
  const current = useQuery({ queryKey: ["points", "settings"], queryFn: getRewardSettings });
  return current.data ? <PointValuesForm current={current.data} /> : null;
}

function PointValuesForm({ current }: { current: RewardSettings }) {
  const client = useQueryClient();
  const [values, setValues] = useState<Record<string, string>>(() =>
    Object.fromEntries(VALUE_FIELDS.map(([k]) => [k, String(current[k])])),
  );
  const action = useAction();
  const submit = (event: FormEvent) => {
    event.preventDefault();
    void action.run(async () => {
      const changes = Object.fromEntries(VALUE_FIELDS.map(([k]) => [k, Number(values[k])]));
      await updateRewardSettings(changes);
      await client.invalidateQueries({ queryKey: ["points", "settings"] });
      return "Point values saved.";
    });
  };
  return (
    <form onSubmit={submit} className="stack" aria-label="Point values">
      {VALUE_FIELDS.map(([key, label]) => (
        <label key={key}>
          {label}
          <input
            name={key}
            type="number"
            min={0}
            max={1000}
            value={values[key] ?? ""}
            onChange={(e) => setValues({ ...values, [key]: e.target.value })}
            required
          />
        </label>
      ))}
      <Feedback error={action.error} message={action.message} />
      <button type="submit" disabled={action.busy}>
        Save point values
      </button>
    </form>
  );
}

/** REQ-038, REQ-039: balances, the ledger, adjustments and redemptions, and point values. */
export function ConsoleRewards() {
  const balances = useQuery({ queryKey: ["points", "balances"], queryFn: listBalances });
  const [memberId, setMemberId] = useState("");
  const entries = useQuery({
    queryKey: ["points", "entries", memberId],
    queryFn: () => listEntries(memberId),
  });
  const names = new Map((balances.data ?? []).map((b) => [b.member_id, b.display_name]));
  return (
    <ConsoleLayout title="Rewards">
      {(user) => (
        <>
          <h2>Balances</h2>
          <BalanceList balances={balances.data ?? []} />
          <h2>Add or spend points</h2>
          <EntryForm balances={balances.data ?? []} />
          <h2>History</h2>
          <label>
            Show
            <select name="filter_member" value={memberId} onChange={(e) => setMemberId(e.target.value)}>
              <option value="">Everyone</option>
              {(balances.data ?? []).map((b) => (
                <option key={b.member_id} value={b.member_id}>
                  {b.display_name}
                </option>
              ))}
            </select>
          </label>
          <LedgerList
            entries={entries.data ?? []}
            zone={displayZone(user.timezone, user.household_timezone)}
            names={names}
          />
          <h2>Point values</h2>
          <PointValues />
        </>
      )}
    </ConsoleLayout>
  );
}
