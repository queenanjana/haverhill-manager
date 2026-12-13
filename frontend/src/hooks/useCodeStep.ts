import { useState } from "react";

import { resendCode, verifyCode, type Challenge, type User } from "../api/auth";
import { ApiError } from "../api/client";

/** State for the "enter the code we sent" step shared by sign-in and password setup. */
export function useCodeStep(onSignedIn: (user: User) => void) {
  const [challenge, setChallenge] = useState<Challenge | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (code: string, trustDevice: boolean) => {
    if (!challenge) return;
    setBusy(true);
    setError(null);
    try {
      onSignedIn(await verifyCode(challenge.challenge_id, code, trustDevice));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Something went wrong. Try again.");
      if (e instanceof ApiError && e.status === 410) setChallenge(null);
    } finally {
      setBusy(false);
    }
  };

  const resend = async () => {
    if (!challenge) return;
    try {
      setChallenge(await resendCode(challenge.challenge_id));
      setError(null);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not send another code.");
    }
  };

  return { challenge, setChallenge, error, setError, busy, setBusy, submit, resend };
}
