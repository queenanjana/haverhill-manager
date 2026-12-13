import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";

import type { User } from "../api/auth";
import {
  createInvitation,
  listInvitations,
  resendInvitation,
  revokeInvitation,
  type NewInvitation,
} from "../api/invitations";
import { Feedback, useAction } from "../components/account/useAction";
import { ConsoleLayout } from "./console/ConsoleLayout";
import { displayZone, formatDateTime } from "../utils/datetime";

const KEY = ["invitations"] as const;
const ROLE_NAMES = { admin: "Administrator", guardian: "Parent (guardian)", member: "Family member" };

function InviteForm() {
  const client = useQueryClient();
  const [form, setForm] = useState<NewInvitation>({
    channel: "email",
    destination: "",
    role: "member",
    display_name: "",
  });
  const action = useAction("destination");
  const submit = (event: FormEvent) => {
    event.preventDefault();
    void action.run(async () => {
      const created = await createInvitation(form);
      setForm({ ...form, destination: "", display_name: "" });
      await client.invalidateQueries({ queryKey: KEY });
      return `Invitation sent to ${created.destination_hint}.`;
    });
  };
  return (
    <form onSubmit={submit} className="stack" aria-label="Invite someone">
      <h2>Invite someone</h2>
      <label>
        Name
        <input
          name="display_name"
          value={form.display_name}
          onChange={(e) => setForm({ ...form, display_name: e.target.value })}
        />
      </label>
      <label>
        Send by
        <select
          name="channel"
          value={form.channel}
          onChange={(e) => setForm({ ...form, channel: e.target.value === "sms" ? "sms" : "email" })}
        >
          <option value="email">Email</option>
          <option value="sms">Text message</option>
        </select>
      </label>
      <label>
        {form.channel === "sms" ? "Mobile number" : "Email address"}
        <input
          name="destination"
          type={form.channel === "sms" ? "tel" : "email"}
          required
          value={form.destination}
          onChange={(e) => setForm({ ...form, destination: e.target.value })}
        />
      </label>
      <label>
        Role
        <select
          name="role"
          value={form.role}
          onChange={(e) => setForm({ ...form, role: e.target.value as NewInvitation["role"] })}
        >
          {Object.entries(ROLE_NAMES).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </label>
      <Feedback error={action.error} message={action.message} />
      <button type="submit" disabled={action.busy}>
        Send invitation
      </button>
    </form>
  );
}

function InvitationList({ user }: { user: User }) {
  const client = useQueryClient();
  const zone = displayZone(user.timezone, user.household_timezone);
  const invitations = useQuery({ queryKey: KEY, queryFn: listInvitations });
  const refresh = () => client.invalidateQueries({ queryKey: KEY });
  const revoke = useMutation({ mutationFn: revokeInvitation, onSuccess: refresh });
  const resend = useMutation({ mutationFn: resendInvitation, onSuccess: refresh });
  return (
    <section className="stack" aria-label="Invitations">
      <h2>Invitations</h2>
      {invitations.data?.length === 0 && <p className="muted">No invitations yet.</p>}
      <ul className="rows">
        {invitations.data?.map((invitation) => (
          <li key={invitation.id}>
            <span>
              {invitation.display_name || invitation.destination_hint} · {ROLE_NAMES[invitation.role]}
              <span className="muted">
                {" "}
                · {invitation.status}
                {invitation.status === "pending" && `, until ${formatDateTime(invitation.expires_at, zone)}`}
              </span>
            </span>
            {(invitation.status === "pending" || invitation.status === "expired") && (
              <span>
                <button type="button" className="link" onClick={() => resend.mutate(invitation.id)}>
                  Send again
                </button>
                <button type="button" className="link" onClick={() => revoke.mutate(invitation.id)}>
                  Revoke
                </button>
              </span>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}

/** REQ-002 under System (REQ-037): administrators invite people and revoke or re-send invitations. */
export function AdminInvitations() {
  return (
    <ConsoleLayout title="System: invitations">
      {(user) =>
        user.role === "admin" ? (
          <>
            <InviteForm />
            <InvitationList user={user} />
          </>
        ) : (
          <p>Only an administrator can open System.</p>
        )
      }
    </ConsoleLayout>
  );
}
