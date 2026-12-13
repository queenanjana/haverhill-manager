import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";

import type { User } from "../api/auth";
import { listMembers } from "../api/members";
import { listPractice, logPractice } from "../api/practice";
import { Feedback, useAction } from "../components/account/useAction";
import { Layout } from "../components/Layout";
import { PracticeTimer } from "../components/PracticeTimer";
import { RequireUser } from "../components/RequireUser";
import { displayZone, formatDateTime, localInputToUtc, utcStamp, utcToLocalInput } from "../utils/datetime";

const KEY = ["practice"] as const;

function LogForm({ user, zone }: { user: User; zone: string }) {
  const client = useQueryClient();
  const isParent = user.role !== "member";
  const members = useQuery({ queryKey: ["members"], queryFn: listMembers, enabled: isParent });
  const [memberId, setMemberId] = useState(user.member_id ?? "");
  const [instrument, setInstrument] = useState("");
  const [startedAt, setStartedAt] = useState(utcToLocalInput(utcStamp(), zone));
  const [minutes, setMinutes] = useState("");
  const [notes, setNotes] = useState("");
  const action = useAction("duration_minutes");
  const submit = (event: FormEvent) => {
    event.preventDefault();
    void action.run(async () => {
      await logPractice({
        member_id: memberId,
        instrument,
        started_at: localInputToUtc(startedAt, zone),
        duration_minutes: Number(minutes),
        notes: notes || null,
      });
      await client.invalidateQueries({ queryKey: KEY });
      setMinutes("");
      setNotes("");
      return "Practice logged.";
    });
  };
  return (
    <form onSubmit={submit} className="stack" aria-label="Log practice">
      <PracticeTimer
        onStop={(start, mins) => {
          setStartedAt(utcToLocalInput(utcStamp(start), zone));
          setMinutes(String(mins));
        }}
      />
      {isParent && (
        <label>
          Who
          <select name="member_id" value={memberId} onChange={(e) => setMemberId(e.target.value)} required>
            <option value="">Choose…</option>
            {(members.data ?? []).map((m) => (
              <option key={m.id} value={m.id}>
                {m.display_name}
              </option>
            ))}
          </select>
        </label>
      )}
      <label>
        Instrument
        <input
          name="instrument"
          value={instrument}
          onChange={(e) => setInstrument(e.target.value)}
          required
        />
      </label>
      <label>
        Started
        <input
          name="started_at"
          type="datetime-local"
          value={startedAt}
          onChange={(e) => setStartedAt(e.target.value)}
          required
        />
      </label>
      <label>
        Minutes
        <input
          name="duration_minutes"
          type="number"
          min={1}
          max={600}
          value={minutes}
          onChange={(e) => setMinutes(e.target.value)}
          required
        />
      </label>
      <label>
        Notes
        <input name="notes" value={notes} onChange={(e) => setNotes(e.target.value)} />
      </label>
      <Feedback error={action.error} message={action.message} />
      <button type="submit" disabled={action.busy}>
        Log practice
      </button>
    </form>
  );
}

function Recent({ zone }: { zone: string }) {
  const sessions = useQuery({ queryKey: KEY, queryFn: listPractice });
  if (!sessions.data) return null;
  if (sessions.data.length === 0) return <p className="muted">No practice logged yet.</p>;
  return (
    <ul className="rows" aria-label="Recent practice">
      {sessions.data.map((s) => (
        <li key={s.id}>
          <span>
            <span className="dot" style={{ background: s.member.colour }} aria-hidden />
            {formatDateTime(s.started_at, zone)} · {s.member.display_name} · {s.instrument}
            {s.notes && <span className="muted"> · {s.notes}</span>}
          </span>
          <span>{s.duration_minutes} min</span>
        </li>
      ))}
    </ul>
  );
}

/** REQ-017: log practice (with a timer) and see recent sessions. */
export function PracticeLog() {
  return (
    <RequireUser>
      {(user) => {
        const zone = displayZone(user.timezone, user.household_timezone);
        return (
          <Layout title="Practice" user={user}>
            <LogForm user={user} zone={zone} />
            <h2>Recent</h2>
            <Recent zone={zone} />
          </Layout>
        );
      }}
    </RequireUser>
  );
}
