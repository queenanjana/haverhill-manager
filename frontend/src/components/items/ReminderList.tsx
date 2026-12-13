import type { ReminderSetting } from "../../api/items";

type Reminder = Omit<ReminderSetting, "id">;

const OFFSETS: [number, string][] = [
  [0, "At the start"],
  [10, "10 minutes before"],
  [30, "30 minutes before"],
  [60, "1 hour before"],
  [1440, "1 day before"],
];

export const reminderAt = (offset: number): Reminder => ({
  offset_minutes: offset,
  channels: null,
  repeat_every_minutes: null,
  repeat_max: null,
});

/** Linked reminders for a task or calendar event (REQ-040, REQ-041). */
export function ReminderList({
  value,
  onChange,
}: {
  value: Reminder[];
  onChange: (next: Reminder[]) => void;
}) {
  return (
    <fieldset className="stack">
      <legend>Reminders</legend>
      {value.map((reminder, index) => (
        <div key={index} className="row">
          <select
            aria-label={`Reminder ${index + 1}`}
            value={reminder.offset_minutes}
            onChange={(e) =>
              onChange(
                value.map((r, i) => (i === index ? { ...r, offset_minutes: Number(e.target.value) } : r)),
              )
            }
          >
            {OFFSETS.map(([minutes, label]) => (
              <option key={minutes} value={minutes}>
                {label}
              </option>
            ))}
          </select>
          <button
            type="button"
            className="link"
            onClick={() => onChange(value.filter((_, i) => i !== index))}
          >
            Remove
          </button>
        </div>
      ))}
      <button type="button" className="link" onClick={() => onChange([...value, reminderAt(60)])}>
        Add a reminder
      </button>
    </fieldset>
  );
}
