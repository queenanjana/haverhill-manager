import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { listAuditEvents, listUsers } from "../../api/admin";
import { displayZone, formatDateTime } from "../../utils/datetime";
import { SystemLayout } from "./SystemLayout";

const ACTIONS = [
  ["", "All actions"],
  ["auth.*", "Sign-ins"],
  ["auth.sign_in_failed", "Failed sign-ins"],
  ["invitation.*", "Invitations"],
  ["user.*", "User changes"],
  ["settings.changed", "Settings changes"],
] as const;

/** REQ-027: who did what, from where and when; newest first. */
export function AdminAudit() {
  const [action, setAction] = useState("");
  const [actor, setActor] = useState("");
  const users = useQuery({ queryKey: ["admin", "users"], queryFn: listUsers });
  const events = useQuery({
    queryKey: ["admin", "audit", action, actor],
    queryFn: () => listAuditEvents(action, actor),
  });
  const nameOf = (id: string | null) =>
    id ? (users.data?.find((u) => u.id === id)?.display_name ?? id.slice(0, 8)) : "someone unknown";
  return (
    <SystemLayout title="audit log">
      {(me) => {
        const zone = displayZone(me.timezone, me.household_timezone);
        return (
          <section className="stack" aria-label="Audit log">
            <h2>Audit log</h2>
            <div className="row">
              <label>
                Action
                <select value={action} onChange={(e) => setAction(e.target.value)}>
                  {ACTIONS.map(([value, label]) => (
                    <option key={value} value={value}>
                      {label}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Who
                <select value={actor} onChange={(e) => setActor(e.target.value)}>
                  <option value="">Anyone</option>
                  {users.data?.map((u) => (
                    <option key={u.id} value={u.id}>
                      {u.display_name || u.email || u.id}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            {events.data?.length === 0 && <p className="muted">Nothing recorded.</p>}
            <ul className="rows">
              {events.data?.map((event) => (
                <li key={event.id}>
                  <span>
                    {formatDateTime(event.created_at, zone)} · {event.action} by {nameOf(event.actor_user_id)}
                    {event.target_type && (
                      <span className="muted">
                        {" "}
                        · {event.target_type} {event.target_id?.slice(0, 8)}
                      </span>
                    )}
                    {event.ip && <span className="muted"> · from {event.ip}</span>}
                  </span>
                </li>
              ))}
            </ul>
          </section>
        );
      }}
    </SystemLayout>
  );
}
