import { useState, type FormEvent } from "react";
import { Link } from "react-router";

import { confirmReset, requestReset, type ResetStarted } from "../api/account";
import { ApiError } from "../api/client";
import { Layout } from "../components/Layout";

/** REQ-006: ask for a code, then enter it with a new password. */
export function PasswordReset() {
  const [identifier, setIdentifier] = useState("");
  const [reset, setReset] = useState<ResetStarted | null>(null);
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);

  const run = async (action: () => Promise<void>) => {
    setBusy(true);
    setError(null);
    try {
      await action();
    } catch (e) {
      if (e instanceof ApiError) {
        setError(e.fieldError("password") ?? e.message);
        if (e.status === 410) setReset(null);
      } else setError("Something went wrong. Try again.");
    } finally {
      setBusy(false);
    }
  };

  const start = (event: FormEvent) => {
    event.preventDefault();
    void run(async () => setReset(await requestReset(identifier)));
  };
  const finish = (event: FormEvent) => {
    event.preventDefault();
    if (!reset) return;
    void run(async () => {
      await confirmReset(reset.reset_id, code.trim(), password);
      setDone(true);
    });
  };

  if (done)
    return (
      <Layout title="Password changed">
        <p>Your password is changed and you are signed out everywhere.</p>
        <Link to="/sign-in">Sign in</Link>
      </Layout>
    );

  return (
    <Layout title="Reset your password">
      {reset ? (
        <form onSubmit={finish} className="stack" aria-label="Choose a new password">
          <p>If that account exists, we sent it a 6-digit code. It works for 10 minutes.</p>
          <label>
            Code
            <input
              name="code"
              inputMode="numeric"
              autoComplete="one-time-code"
              pattern="\d{6}"
              maxLength={6}
              required
              value={code}
              onChange={(e) => setCode(e.target.value)}
            />
          </label>
          <label>
            New password (at least 12 characters)
            <input
              name="password"
              type="password"
              autoComplete="new-password"
              minLength={12}
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </label>
          {error && (
            <p role="alert" className="error">
              {error}
            </p>
          )}
          <button type="submit" disabled={busy}>
            Change password
          </button>
        </form>
      ) : (
        <form onSubmit={start} className="stack" aria-label="Request a code">
          <label>
            Email or mobile number
            <input
              name="identifier"
              autoComplete="username"
              required
              value={identifier}
              onChange={(e) => setIdentifier(e.target.value)}
            />
          </label>
          {error && (
            <p role="alert" className="error">
              {error}
            </p>
          )}
          <button type="submit" disabled={busy}>
            Send a code
          </button>
          <Link to="/sign-in">Back to sign in</Link>
        </form>
      )}
    </Layout>
  );
}
