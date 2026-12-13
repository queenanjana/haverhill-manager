import { useState, type FormEvent } from "react";

import { changePassword } from "../../api/account";
import { Feedback, useAction } from "./useAction";

/** REQ-010: needs the current password; other sessions end. */
export function PasswordForm() {
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const action = useAction();
  const submit = (event: FormEvent) => {
    event.preventDefault();
    void action.run(async () => {
      await changePassword(current, next);
      setCurrent("");
      setNext("");
      return "Password changed. Your other devices are signed out.";
    });
  };
  return (
    <form onSubmit={submit} className="stack" aria-label="Change password">
      <h2>Password</h2>
      <label>
        Current password
        <input
          name="current_password"
          type="password"
          autoComplete="current-password"
          required
          value={current}
          onChange={(e) => setCurrent(e.target.value)}
        />
      </label>
      <label>
        New password (at least 12 characters)
        <input
          name="new_password"
          type="password"
          autoComplete="new-password"
          minLength={12}
          required
          value={next}
          onChange={(e) => setNext(e.target.value)}
        />
      </label>
      <Feedback error={action.error} message={action.message} />
      <button type="submit" disabled={action.busy}>
        Change password
      </button>
    </form>
  );
}
