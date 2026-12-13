import { useState } from "react";

import { ApiError } from "../../api/client";

/** Busy, error and success-message state for one form; `field` picks a field error to show first. */
export function useAction(field?: string) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const run = async (action: () => Promise<string | null>) => {
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      setMessage(await action());
    } catch (e) {
      if (e instanceof ApiError)
        setError((field && e.fieldError(field)) || e.problem?.errors?.[0]?.message || e.message);
      else setError("Something went wrong. Try again.");
    } finally {
      setBusy(false);
    }
  };
  return { busy, error, message, run };
}

export function Feedback({ error, message }: { error: string | null; message: string | null }) {
  if (error)
    return (
      <p role="alert" className="error">
        {error}
      </p>
    );
  return message ? <p role="status">{message}</p> : null;
}
