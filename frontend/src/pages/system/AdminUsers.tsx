import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { endSessions, listUsers, updateUser, type AdminUser, type UserChanges } from "../../api/admin";
import type { User } from "../../api/auth";
import { ApiError } from "../../api/client";
import { displayZone, formatDateTime } from "../../utils/datetime";
import { SystemLayout } from "./SystemLayout";

const KEY = ["admin", "users"] as const;
const ROLE_NAMES = { admin: "Administrator", guardian: "Parent (guardian)", member: "Family member" };

function UserRow({ person, me, zone }: { person: AdminUser; me: User; zone: string }) {
  const client = useQueryClient();
  const [notice, setNotice] = useState<string | null>(null);
  const done = (text: string) => async () => {
    setNotice(text);
    await client.invalidateQueries({ queryKey: KEY });
  };
  const failed = (e: Error) =>
    setNotice(e instanceof ApiError ? e.message : "Something went wrong. Try again.");
  const change = useMutation({
    mutationFn: (changes: UserChanges) => updateUser(person.id, changes),
    onSuccess: done("Saved."),
    onError: failed,
  });
  const signOut = useMutation({
    mutationFn: () => endSessions(person.id),
    onSuccess: done("Signed out everywhere."),
    onError: failed,
  });
  const label = person.display_name || person.email || person.phone_e164 || person.id;
  return (
    <li>
      <span>
        {label}
        {person.id === me.id && " (you)"}
        <span className="muted">
          {" "}
          · {person.status}
          {person.last_login_at && ` · last signed in ${formatDateTime(person.last_login_at, zone)}`}
        </span>
        {notice && <span role="status"> · {notice}</span>}
      </span>
      <span>
        <select
          aria-label={`Role for ${label}`}
          value={person.role}
          onChange={(e) => change.mutate({ role: e.target.value as AdminUser["role"] })}
        >
          {Object.entries(ROLE_NAMES).map(([value, name]) => (
            <option key={value} value={value}>
              {name}
            </option>
          ))}
        </select>
        {person.status !== "pending" && (
          <button
            type="button"
            className="link"
            onClick={() => change.mutate({ status: person.status === "active" ? "disabled" : "active" })}
          >
            {person.status === "active" ? "Disable" : "Enable"}
          </button>
        )}
        <button type="button" className="link" onClick={() => change.mutate({ reset_mfa: true })}>
          Reset second step
        </button>
        <button type="button" className="link" onClick={() => signOut.mutate()}>
          Sign out everywhere
        </button>
      </span>
    </li>
  );
}

/** REQ-025: change roles, disable accounts, reset the second step and end sessions. */
export function AdminUsers() {
  const users = useQuery({ queryKey: KEY, queryFn: listUsers });
  return (
    <SystemLayout title="users">
      {(me) => (
        <section className="stack" aria-label="Users">
          <h2>Users</h2>
          <p className="muted">
            Disabling someone signs them out everywhere. The household always keeps one active administrator.
          </p>
          <ul className="rows">
            {users.data?.map((person) => (
              <UserRow
                key={person.id}
                person={person}
                me={me}
                zone={displayZone(me.timezone, me.household_timezone)}
              />
            ))}
          </ul>
        </section>
      )}
    </SystemLayout>
  );
}
