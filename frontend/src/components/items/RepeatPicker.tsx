import { PRESET_LABELS, type Preset, type Repeat } from "../../utils/recurrence";

/** Repeat preset and optional end date (REQ-013, REQ-036). */
export function RepeatPicker({
  value,
  until,
  onChange,
  onUntil,
}: {
  value: Repeat;
  until: string;
  onChange: (next: Repeat) => void;
  onUntil: (next: string) => void;
}) {
  const unit = value.preset === "minutes" ? "minutes" : value.preset === "hours" ? "hours" : null;
  return (
    <>
      <label>
        Repeat
        <select
          name="repeat"
          value={value.preset}
          onChange={(e) =>
            onChange({ preset: e.target.value as Preset, every: e.target.value === "minutes" ? 15 : 1 })
          }
        >
          {Object.entries(PRESET_LABELS).map(([preset, label]) => (
            <option key={preset} value={preset}>
              {label}
            </option>
          ))}
        </select>
      </label>
      {unit && (
        <label>
          Every how many {unit}
          <input
            name="repeat_every"
            type="number"
            min={unit === "minutes" ? 5 : 1}
            value={value.every}
            onChange={(e) => onChange({ ...value, every: Number(e.target.value) })}
          />
        </label>
      )}
      {value.preset !== "once" && (
        <label>
          End date (optional)
          <input name="rrule_until" type="date" value={until} onChange={(e) => onUntil(e.target.value)} />
        </label>
      )}
    </>
  );
}
