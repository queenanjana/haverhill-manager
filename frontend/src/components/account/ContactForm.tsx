import { useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";

import { confirmContactCode, updateMe } from "../../api/account";
import type { Challenge, User } from "../../api/auth";
import { ME_KEY } from "../../hooks/useCurrentUser";
import { displayZone, formatTime } from "../../utils/datetime";
import { Feedback, useAction } from "./useAction";

type Field = "email" | "phone_e164";

/** REQ-010: a new email address or mobile number takes effect only after its code is entered. */
export function ContactForm({ user, field }: { user: User; field: Field }) {
  const client = useQueryClient();
  const [value, setValue] = useState(user[field] ?? "");
  const [code, setCode] = useState("");
  const [challenge, setChallenge] = useState<Challenge | null>(null);
  const action = useAction(field);
  const label = field === "email" ? "Email address" : "Mobile number";

  const start = (event: FormEvent) => {
    event.preventDefault();
    void action.run(async () => {
      const result = await updateMe({ [field]: value.trim() || null });
      if (result.kind === "challenge") {
        setChallenge(result.challenge);
        return null;
      }
      client.setQueryData(ME_KEY, result.user);
      return "Saved.";
    });
  };
  const confirm = (event: FormEvent) => {
    event.preventDefault();
    if (!challenge) return;
    void action.run(async () => {
      await confirmContactCode(challenge.challenge_id, code.trim());
      setChallenge(null);
      setCode("");
      await client.invalidateQueries({ queryKey: ME_KEY });
      return `${label} changed.`;
    });
  };

  if (challenge)
    return (
      <form onSubmit={confirm} className="stack" aria-label={`Confirm ${label.toLowerCase()}`}>
        <p>
          We sent a code to <strong>{challenge.destination_hint}</strong>. It works until{" "}
          {formatTime(challenge.expires_at, displayZone(user.timezone, user.household_timezone))}.
        </p>
        <label>
          Code
          <input
            name="code"
            inputMode="numeric"
            pattern="\d{6}"
            maxLength={6}
            required
            value={code}
            onChange={(e) => setCode(e.target.value)}
          />
        </label>
        <Feedback error={action.error} message={action.message} />
        <button type="submit" disabled={action.busy}>
          Confirm
        </button>
      </form>
    );
  return (
    <form onSubmit={start} className="stack" aria-label={label}>
      <label>
        {label}
        <input
          name={field}
          type={field === "email" ? "email" : "tel"}
          value={value}
          onChange={(e) => setValue(e.target.value)}
        />
      </label>
      <Feedback error={action.error} message={action.message} />
      <button type="submit" disabled={action.busy}>
        Change {label.toLowerCase()}
      </button>
    </form>
  );
}
