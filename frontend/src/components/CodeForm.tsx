import { useState, type FormEvent } from "react";

import type { Challenge } from "../api/auth";
import { formatTime } from "../utils/datetime";

interface CodeFormProps {
  challenge: Challenge;
  timeZone: string;
  busy: boolean;
  error: string | null;
  showTrustToggle: boolean;
  onSubmit: (code: string, trustDevice: boolean) => void;
  onResend: () => void;
}

export function CodeForm({
  challenge,
  timeZone,
  busy,
  error,
  showTrustToggle,
  onSubmit,
  onResend,
}: CodeFormProps) {
  const [code, setCode] = useState("");
  const [trust, setTrust] = useState(false);
  const submit = (event: FormEvent) => {
    event.preventDefault();
    onSubmit(code.trim(), trust);
  };
  return (
    <form onSubmit={submit} className="stack" aria-label="Enter your code">
      <p>
        We sent a 6-digit code by {challenge.channel === "sms" ? "text message" : "email"} to{" "}
        <strong>{challenge.destination_hint}</strong>. It works until{" "}
        {formatTime(challenge.expires_at, timeZone)}.
      </p>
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
      {showTrustToggle && (
        <label className="toggle">
          <input type="checkbox" checked={trust} onChange={(e) => setTrust(e.target.checked)} />
          Trust this device for 30 days
        </label>
      )}
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      <button type="submit" disabled={busy}>
        {busy ? "Checking…" : "Continue"}
      </button>
      <button type="button" className="link" onClick={onResend}>
        Send another code
      </button>
    </form>
  );
}
