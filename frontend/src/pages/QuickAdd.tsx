import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router";

import type { User } from "../api/auth";
import { createItem, type Item } from "../api/items";
import { Feedback, useAction } from "../components/account/useAction";
import { RepeatPicker } from "../components/items/RepeatPicker";
import { Layout } from "../components/Layout";
import { RequireUser } from "../components/RequireUser";
import { displayZone, localInputToUtc, utcToLocalInput } from "../utils/datetime";
import { ONCE, nextWholeHour, toRule } from "../utils/recurrence";

const KINDS: [Item["type"], string][] = [
  ["reminder", "Reminder"],
  ["task", "Task"],
  ["event", "Calendar event"],
];

/** REQ-036: a member adds their own task, event or reminder in a few taps. Defaults: a reminder, today, at the
 * next whole hour, once. Everything else is changed later in the full editor. */
function QuickAddForm({ user }: { user: User }) {
  const navigate = useNavigate();
  const zone = displayZone(user.timezone, user.household_timezone);
  const [type, setType] = useState<Item["type"]>("reminder");
  const [title, setTitle] = useState("");
  const [start, setStart] = useState(() => nextWholeHour(utcToLocalInput(new Date().toISOString(), zone)));
  const [repeat, setRepeat] = useState(ONCE);
  const [until, setUntil] = useState("");
  const action = useAction("title");

  if (!user.member_id) return <p>Your account has no family member profile yet. Ask a parent to link one.</p>;
  const memberId = user.member_id;

  const submit = (event: FormEvent) => {
    event.preventDefault();
    void action.run(async () => {
      const rule = toRule(repeat, start);
      await createItem({
        type,
        title,
        notes: null,
        location: null,
        start_at: localInputToUtc(start, zone),
        duration_minutes: type === "reminder" ? null : 30,
        rrule: rule,
        rrule_until: rule && until ? until : null,
        assignment_mode: "each",
        assignee_member_ids: [memberId],
        grace_minutes: 60,
      });
      void navigate("/");
      return "Added.";
    });
  };

  return (
    <form onSubmit={submit} className="stack" aria-label="Quick add">
      <fieldset>
        <legend>Kind</legend>
        {KINDS.map(([value, label]) => (
          <label key={value} className="toggle">
            <input
              type="radio"
              name="type"
              value={value}
              checked={type === value}
              onChange={() => setType(value)}
            />
            {label}
          </label>
        ))}
      </fieldset>
      <label>
        Title
        <input name="title" required value={title} onChange={(e) => setTitle(e.target.value)} />
      </label>
      <label>
        When
        <input
          name="start_at"
          type="datetime-local"
          required
          value={start}
          onChange={(e) => setStart(e.target.value)}
        />
      </label>
      <RepeatPicker value={repeat} until={until} onChange={setRepeat} onUntil={setUntil} />
      <Feedback error={action.error} message={action.message} />
      <button type="submit" disabled={action.busy}>
        Add
      </button>
    </form>
  );
}

export function QuickAdd() {
  return (
    <RequireUser>
      {(user) => (
        <Layout title="Add" user={user}>
          <QuickAddForm user={user} />
        </Layout>
      )}
    </RequireUser>
  );
}
