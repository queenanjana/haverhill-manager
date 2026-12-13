import { useState, type FormEvent } from "react";

import { updateMe } from "../../api/account";
import type { User } from "../../api/auth";
import { useSetCurrentUser } from "../../hooks/useCurrentUser";
import { timeZoneOptions } from "../../utils/datetime";
import { Feedback, useAction } from "./useAction";

/** Name, display time zone (REQ-010) and second-factor channel. */
export function ProfileForm({ user }: { user: User }) {
  const setUser = useSetCurrentUser();
  const [name, setName] = useState(user.display_name);
  const [zone, setZone] = useState(user.timezone ?? "");
  const [channel, setChannel] = useState(user.mfa_channel);
  const action = useAction();
  const submit = (event: FormEvent) => {
    event.preventDefault();
    void action.run(async () => {
      const result = await updateMe({ display_name: name, timezone: zone || null, mfa_channel: channel });
      if (result.kind === "saved") setUser(result.user);
      return "Saved.";
    });
  };
  return (
    <form onSubmit={submit} className="stack" aria-label="Profile">
      <h2>Profile</h2>
      <label>
        Name
        <input name="display_name" required value={name} onChange={(e) => setName(e.target.value)} />
      </label>
      <label>
        Time zone for showing times
        <select name="timezone" value={zone} onChange={(e) => setZone(e.target.value)}>
          <option value="">Household time zone ({user.household_timezone})</option>
          {timeZoneOptions(user.timezone, user.household_timezone).map((z) => (
            <option key={z} value={z}>
              {z}
            </option>
          ))}
        </select>
      </label>
      <label>
        Send sign-in codes by
        <select
          name="mfa_channel"
          value={channel}
          onChange={(e) => setChannel(e.target.value === "sms" ? "sms" : "email")}
        >
          <option value="email">Email</option>
          <option value="sms" disabled={!user.phone_e164}>
            Text message
          </option>
        </select>
      </label>
      <Feedback error={action.error} message={action.message} />
      <button type="submit" disabled={action.busy}>
        Save profile
      </button>
    </form>
  );
}
