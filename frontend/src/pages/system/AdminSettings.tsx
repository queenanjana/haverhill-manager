import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";

import {
  CHANNELS,
  getSettings,
  sendTestMessage,
  updateSettings,
  type Channel,
  type SettingsChanges,
  type SystemSettings,
} from "../../api/admin";
import { Feedback, useAction } from "../../components/account/useAction";
import { timeZoneOptions } from "../../utils/datetime";
import { SystemLayout } from "./SystemLayout";

const KEY = ["admin", "settings"] as const;
const CHANNEL_NAMES: Record<Channel, string> = {
  ntfy: "ntfy",
  telegram: "Telegram",
  email: "Email",
  sms: "Text message",
  push: "Browser push",
};

function SettingsForm({ current }: { current: SystemSettings }) {
  const client = useQueryClient();
  const [form, setForm] = useState<SettingsChanges>({
    household_name: current.household_name,
    household_timezone: current.household_timezone,
    trusted_device_days: current.trusted_device_days,
    sms_provider: current.sms_provider,
    default_channels: current.default_channels,
    backup_time: current.backup_time,
  });
  const action = useAction();
  const submit = (event: FormEvent) => {
    event.preventDefault();
    void action.run(async () => {
      await updateSettings(form);
      await client.invalidateQueries({ queryKey: KEY });
      return "Settings saved.";
    });
  };
  const channels = form.default_channels ?? [];
  const toggle = (channel: Channel) =>
    setForm({
      ...form,
      default_channels: channels.includes(channel)
        ? channels.filter((c) => c !== channel)
        : [...channels, channel],
    });
  return (
    <form onSubmit={submit} className="stack" aria-label="Household settings">
      <h2>Household</h2>
      <label>
        Household name
        <input
          value={form.household_name}
          onChange={(e) => setForm({ ...form, household_name: e.target.value })}
        />
      </label>
      <label>
        Household time zone
        <select
          value={form.household_timezone}
          onChange={(e) => setForm({ ...form, household_timezone: e.target.value })}
        >
          {timeZoneOptions(current.household_timezone).map((zone) => (
            <option key={zone} value={zone}>
              {zone}
            </option>
          ))}
        </select>
      </label>
      <label>
        Remember trusted devices for (days, 0 to 30)
        <input
          type="number"
          min={0}
          max={30}
          value={form.trusted_device_days}
          onChange={(e) => setForm({ ...form, trusted_device_days: Number(e.target.value) })}
        />
      </label>
      <label>
        Text message provider
        <select
          value={form.sms_provider}
          onChange={(e) =>
            setForm({ ...form, sms_provider: e.target.value as SystemSettings["sms_provider"] })
          }
        >
          <option value="none">None (text messages off)</option>
          <option value="twilio">Twilio</option>
          <option value="android_gateway">Android SMS gateway</option>
        </select>
      </label>
      <fieldset>
        <legend>Default reminder channels</legend>
        {CHANNELS.map((channel) => (
          <label key={channel} className="inline">
            <input type="checkbox" checked={channels.includes(channel)} onChange={() => toggle(channel)} />
            {CHANNEL_NAMES[channel]}
          </label>
        ))}
      </fieldset>
      <label>
        Nightly backup time (household time)
        <input
          type="time"
          value={form.backup_time}
          onChange={(e) => setForm({ ...form, backup_time: e.target.value })}
        />
      </label>
      <Feedback error={action.error} message={action.message} />
      <button type="submit" disabled={action.busy}>
        Save settings
      </button>
    </form>
  );
}

function Messaging({ current }: { current: SystemSettings }) {
  const [channel, setChannel] = useState<Channel>("email");
  const [destination, setDestination] = useState("");
  const action = useAction("destination");
  const submit = (event: FormEvent) => {
    event.preventDefault();
    void action.run(async () => {
      const result = await sendTestMessage(channel, destination);
      return result.delivered ? "Delivered." : `Not delivered: ${result.error ?? "unknown error"}`;
    });
  };
  const status = (ok: boolean) => (ok ? "set up" : "not set up");
  return (
    <section className="stack" aria-label="Messaging">
      <h2>Messaging</h2>
      <ul className="rows">
        <li>
          Email: {status(current.email.configured)}, from {current.email.from_address}
        </li>
        <li>
          Text messages: {status(current.sms.configured)} ({current.sms.provider}
          {current.sms.from_number_hint && `, ${current.sms.from_number_hint}`})
        </li>
        <li>
          Telegram: {status(current.telegram.configured)}
          {current.telegram.bot_username && ` (@${current.telegram.bot_username})`}
        </li>
        <li>ntfy: {status(current.ntfy.configured)}</li>
        <li>Browser push: {status(current.push.configured)}</li>
        <li>Allowed networks: {current.allowed_networks.join(", ")}</li>
      </ul>
      <p className="muted">
        Passwords and tokens live only in the server's .env file and are never shown here.
      </p>
      <form onSubmit={submit} className="stack" aria-label="Send a test message">
        <h3>Send a test message</h3>
        <label>
          Channel
          <select value={channel} onChange={(e) => setChannel(e.target.value as Channel)}>
            {CHANNELS.map((c) => (
              <option key={c} value={c}>
                {CHANNEL_NAMES[c]}
              </option>
            ))}
          </select>
        </label>
        <label>
          {channel === "email" ? "Email address" : channel === "sms" ? "Mobile number" : "User ID"}
          <input required value={destination} onChange={(e) => setDestination(e.target.value)} />
        </label>
        <Feedback error={action.error} message={action.message} />
        <button type="submit" disabled={action.busy}>
          Send test
        </button>
      </form>
    </section>
  );
}

/** REQ-026, REQ-035: household settings and messaging checks. */
export function AdminSettings() {
  const settings = useQuery({ queryKey: KEY, queryFn: getSettings });
  return (
    <SystemLayout title="settings">
      {() =>
        settings.data ? (
          <>
            <SettingsForm key={JSON.stringify(settings.data)} current={settings.data} />
            <Messaging current={settings.data} />
          </>
        ) : (
          <p className="muted">Loading…</p>
        )
      }
    </SystemLayout>
  );
}
