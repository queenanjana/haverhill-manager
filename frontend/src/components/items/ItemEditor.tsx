import { useState, type FormEvent } from "react";

import type { User } from "../../api/auth";
import { createItem, updateItem, type Item, type ItemInput } from "../../api/items";
import type { Member } from "../../api/members";
import { displayZone, formatDate, localInputToUtc, utcToLocalInput } from "../../utils/datetime";
import { fromRule, toRule } from "../../utils/recurrence";
import { Feedback, useAction } from "../account/useAction";
import { ReminderList, reminderAt } from "./ReminderList";
import { RepeatPicker } from "./RepeatPicker";

const KINDS = { task: "Task", event: "Calendar event", reminder: "Reminder" } as const;

interface Props {
  user: User;
  members: Member[];
  item?: Item;
  onSaved: () => void;
}

/** Create or edit a task, calendar event or reminder (REQ-012). Times are typed in the user's zone. */
export function ItemEditor({ user, members, item, onSaved }: Props) {
  const zone = displayZone(user.timezone, user.household_timezone);
  const [type, setType] = useState<Item["type"]>(item?.type ?? "task");
  const [title, setTitle] = useState(item?.title ?? "");
  const [start, setStart] = useState(item?.start_at ? utcToLocalInput(item.start_at, zone) : "");
  const [duration, setDuration] = useState(String(item?.duration_minutes ?? ""));
  const [assignees, setAssignees] = useState<string[]>(item?.assignee_member_ids ?? []);
  const [mode, setMode] = useState<Item["assignment_mode"]>(item?.assignment_mode ?? "each");
  const [grace, setGrace] = useState(String(item?.grace_minutes ?? 60));
  const [counts, setCounts] = useState(item?.counts_for_rewards ?? true);
  const [notes, setNotes] = useState(item?.notes ?? "");
  const [location, setLocation] = useState(item?.location ?? "");
  const [reminders, setReminders] = useState(
    item?.reminders.map((r) => ({
      offset_minutes: r.offset_minutes,
      channels: r.channels,
      repeat_every_minutes: r.repeat_every_minutes,
      repeat_max: r.repeat_max,
    })) ?? [reminderAt(0)],
  );
  const stored = fromRule(item?.rrule ?? null);
  const [repeat, setRepeat] = useState(stored ?? { preset: "once" as const, every: 1 });
  const [repeatTouched, setRepeatTouched] = useState(stored !== null);
  const [until, setUntil] = useState(item?.rrule_until ? formatDate(item.rrule_until, zone) : "");
  const [nagEvery, setNagEvery] = useState(String(item?.repeat_every_minutes ?? ""));
  const [nagMax, setNagMax] = useState(String(item?.repeat_max ?? ""));
  const action = useAction("title");
  const parent = user.role !== "member";

  const toggle = (id: string) =>
    setAssignees(assignees.includes(id) ? assignees.filter((a) => a !== id) : [...assignees, id]);

  const submit = (event: FormEvent) => {
    event.preventDefault();
    void action.run(async () => {
      const input: ItemInput = {
        type,
        title,
        notes: notes || null,
        location: location || null,
        start_at: localInputToUtc(start, zone),
        duration_minutes: duration ? Number(duration) : null,
        ...(repeatTouched
          ? { rrule: toRule(repeat, start), rrule_until: repeat.preset !== "once" && until ? until : null }
          : {}),
        assignment_mode: mode,
        assignee_member_ids: assignees,
        grace_minutes: Number(grace) || 0,
        ...(type === "task" && parent ? { counts_for_rewards: counts } : {}),
        ...(type !== "reminder" ? { reminders } : {}),
        ...(type === "reminder"
          ? {
              repeat_every_minutes: nagEvery ? Number(nagEvery) : null,
              repeat_max: nagMax ? Number(nagMax) : null,
            }
          : {}),
      };
      if (item) await updateItem(item, { ...input, type: undefined });
      else await createItem(input);
      onSaved();
      return "Saved.";
    });
  };

  return (
    <form onSubmit={submit} className="stack" aria-label={item ? "Edit item" : "New item"}>
      {!item && (
        <label>
          Kind
          <select name="type" value={type} onChange={(e) => setType(e.target.value as Item["type"])}>
            {Object.entries(KINDS).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </label>
      )}
      <label>
        Title
        <input name="title" required value={title} onChange={(e) => setTitle(e.target.value)} />
      </label>
      <label>
        Starts ({zone})
        <input
          name="start_at"
          type="datetime-local"
          required
          value={start}
          onChange={(e) => setStart(e.target.value)}
        />
      </label>
      {!repeatTouched && item?.rrule && <p className="muted">Repeats by a custom rule: {item.rrule}</p>}
      <RepeatPicker
        value={repeat}
        until={until}
        onChange={(next) => {
          setRepeat(next);
          setRepeatTouched(true);
        }}
        onUntil={setUntil}
      />
      {type !== "reminder" && (
        <label>
          Duration in minutes
          <input
            name="duration_minutes"
            type="number"
            min={1}
            value={duration}
            onChange={(e) => setDuration(e.target.value)}
          />
        </label>
      )}
      <fieldset>
        <legend>For</legend>
        {members.map((m) => (
          <label key={m.id} className="toggle">
            <input type="checkbox" checked={assignees.includes(m.id)} onChange={() => toggle(m.id)} />
            {m.display_name}
          </label>
        ))}
      </fieldset>
      {type === "task" && (
        <>
          <label>
            When there are several people
            <select
              name="assignment_mode"
              value={mode}
              onChange={(e) => setMode(e.target.value as Item["assignment_mode"])}
            >
              <option value="each">Each of them does it</option>
              <option value="any">Any one of them</option>
              <option value="rotate">Take turns</option>
            </select>
          </label>
          <label>
            Minutes allowed after the start before it counts as missed
            <input
              name="grace_minutes"
              type="number"
              min={0}
              value={grace}
              onChange={(e) => setGrace(e.target.value)}
            />
          </label>
          {parent && (
            <label className="toggle">
              <input type="checkbox" checked={counts} onChange={(e) => setCounts(e.target.checked)} />
              Counts toward rewards
            </label>
          )}
        </>
      )}
      {type === "event" && (
        <label>
          Location
          <input name="location" value={location} onChange={(e) => setLocation(e.target.value)} />
        </label>
      )}
      {type !== "reminder" && <ReminderList value={reminders} onChange={setReminders} />}
      {type === "reminder" && (
        <fieldset>
          <legend>Remind again until I say got it</legend>
          <label>
            Every how many minutes
            <input
              name="repeat_every_minutes"
              type="number"
              min={1}
              value={nagEvery}
              onChange={(e) => setNagEvery(e.target.value)}
            />
          </label>
          <label>
            At most how many times
            <input
              name="repeat_max"
              type="number"
              min={1}
              max={50}
              value={nagMax}
              onChange={(e) => setNagMax(e.target.value)}
            />
          </label>
        </fieldset>
      )}
      <label>
        Notes
        <textarea name="notes" value={notes} onChange={(e) => setNotes(e.target.value)} />
      </label>
      <Feedback error={action.error} message={action.message} />
      <button type="submit" disabled={action.busy}>
        {item ? "Save changes" : "Create"}
      </button>
    </form>
  );
}
