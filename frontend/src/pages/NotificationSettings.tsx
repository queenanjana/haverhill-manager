import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";

import {
  CHANNELS,
  KINDS,
  enableNtfy,
  enablePush,
  getPreferences,
  listNtfy,
  savePreferences,
  startTelegram,
  unlinkTelegram,
  type Channel,
  type Kind,
  type Preferences,
} from "../api/notifications";
import { Feedback, useAction } from "../components/account/useAction";
import { Layout } from "../components/Layout";
import { RequireUser } from "../components/RequireUser";

const LABELS: Record<Channel, string> = {
  ntfy: "ntfy app",
  telegram: "Telegram",
  email: "Email",
  sms: "Text message",
  push: "Browser",
};
const KIND_LABELS: Record<Kind, string> = { task: "Tasks", event: "Calendar events", reminder: "Reminders" };
const KEY = ["notification-preferences"] as const;

function ChannelsForm({ prefs }: { prefs: Preferences }) {
  const client = useQueryClient();
  const [chosen, setChosen] = useState(prefs.channels_by_type);
  const [quietStart, setQuietStart] = useState(prefs.quiet_start ?? "");
  const [quietEnd, setQuietEnd] = useState(prefs.quiet_end ?? "");
  const action = useAction("channels_by_type");
  const shown = CHANNELS.filter((c) => c !== "sms" || prefs.sms_enabled);
  const toggle = (kind: Kind, channel: Channel) => {
    const current = chosen[kind];
    const next = current.includes(channel) ? current.filter((c) => c !== channel) : [...current, channel];
    setChosen({ ...chosen, [kind]: next });
  };
  const submit = (event: FormEvent) => {
    event.preventDefault();
    void action.run(async () => {
      await savePreferences({
        channels_by_type: chosen,
        quiet_start: quietStart || null,
        quiet_end: quietEnd || null,
      });
      await client.invalidateQueries({ queryKey: KEY });
      return "Saved.";
    });
  };
  return (
    <form onSubmit={submit} className="stack" aria-label="Notification channels">
      {KINDS.map((kind) => (
        <fieldset key={kind}>
          <legend>{KIND_LABELS[kind]}</legend>
          {shown.map((channel) => (
            <label key={channel} className="toggle">
              <input
                type="checkbox"
                checked={chosen[kind].includes(channel)}
                onChange={() => toggle(kind, channel)}
              />
              {LABELS[channel]}
              {!prefs.available_channels.includes(channel) && <span className="muted"> (not set up)</span>}
            </label>
          ))}
        </fieldset>
      ))}
      <fieldset>
        <legend>Quiet hours (urgent items still come through)</legend>
        <label>
          From
          <input
            type="time"
            name="quiet_start"
            value={quietStart}
            onChange={(e) => setQuietStart(e.target.value)}
          />
        </label>
        <label>
          Until
          <input
            type="time"
            name="quiet_end"
            value={quietEnd}
            onChange={(e) => setQuietEnd(e.target.value)}
          />
        </label>
      </fieldset>
      <Feedback error={action.error} message={action.message} />
      <button type="submit" disabled={action.busy}>
        Save
      </button>
    </form>
  );
}

function Setup({ telegramLinked }: { telegramLinked: boolean }) {
  const client = useQueryClient();
  const ntfy = useQuery({ queryKey: ["ntfy"], queryFn: listNtfy });
  const [telegramLink, setTelegramLink] = useState<string | null>(null);
  const action = useAction("platform");
  const refresh = () => client.invalidateQueries();
  const app = ntfy.data?.find((s) => s.platform === "ntfy_app");
  return (
    <section className="stack" aria-label="Set up channels">
      <h2>Set up</h2>
      <div>
        <strong>ntfy app</strong>{" "}
        {app?.subscribe_url ? (
          <>
            subscribe to <a href={app.subscribe_url}>{app.subscribe_url}</a> in the ntfy app.
          </>
        ) : (
          <button
            type="button"
            onClick={() =>
              void action.run(async () => (await enableNtfy(), await refresh(), "ntfy is ready."))
            }
          >
            Get my ntfy topic
          </button>
        )}
      </div>
      <div>
        <strong>Telegram</strong>{" "}
        {telegramLinked ? (
          <button
            type="button"
            className="link"
            onClick={() =>
              void action.run(async () => (await unlinkTelegram(), await refresh(), "Unlinked."))
            }
          >
            Unlink
          </button>
        ) : telegramLink ? (
          <>
            open <a href={telegramLink}>this link</a> and press Start within 15 minutes.
          </>
        ) : (
          <button
            type="button"
            onClick={() =>
              void action.run(async () => (setTelegramLink((await startTelegram()).link_url), "Link ready."))
            }
          >
            Link Telegram
          </button>
        )}
      </div>
      <div>
        <strong>This browser</strong>{" "}
        <button
          type="button"
          onClick={() =>
            void action.run(async () =>
              (await enablePush())
                ? (await refresh(), "Browser notifications are on.")
                : "This browser cannot receive them.",
            )
          }
        >
          Turn on browser notifications
        </button>
      </div>
      <Feedback error={action.error} message={action.message} />
    </section>
  );
}

/** REQ-019: choose channels per kind of item and quiet hours; set up ntfy, Telegram and browser push. */
export function NotificationSettings() {
  const prefs = useQuery({ queryKey: KEY, queryFn: getPreferences });
  return (
    <RequireUser>
      {(user) => (
        <Layout title="Notifications" user={user}>
          {prefs.data && <ChannelsForm key={JSON.stringify(prefs.data)} prefs={prefs.data} />}
          <Setup telegramLinked={user.telegram_linked} />
        </Layout>
      )}
    </RequireUser>
  );
}
